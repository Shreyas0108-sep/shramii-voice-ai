import os
from pathlib import Path
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient
load_dotenv()

def connect():
    return psycopg.connect(os.getenv('DATABASE_URL','postgresql://repair:repair@localhost:5432/repair'),row_factory=dict_row)

def logs():
    return MongoClient(os.getenv('MONGO_URL','mongodb://localhost:27017'),serverSelectionTimeoutMS=5000).repair.calls

def seed():
    with connect() as c:
        c.execute(Path(__file__).with_name('schema.sql').read_text())
        c.execute('TRUNCATE call_responses, visits, waiting_list, customers, technicians RESTART IDENTITY CASCADE')
        for i in range(1,15): c.execute('INSERT INTO customers(id,name) VALUES (%s,%s)',(i,f'Mock Customer {i}'))
        for i in range(1,4): c.execute('INSERT INTO technicians VALUES (%s,%s)',(i,f'Technician {i}'))
        for i in range(10): c.execute("INSERT INTO visits(customer_id,technician_id,visit_date,slot,status) VALUES (%s,%s,current_date+1,%s,'pending')",(i+1,i%3+1,['09:00','11:00','14:00','16:00'][i//3]))
        for i in range(11,15): c.execute('INSERT INTO waiting_list(customer_id,priority) VALUES (%s,%s)',(i,i-10))
    logs().delete_many({})

def schedule():
    with connect() as c: return c.execute('SELECT * FROM final_schedule WHERE visit_date=current_date+1 ORDER BY technician,slot').fetchall()

def visit(vid):
    with connect() as c: return c.execute('SELECT v.*,c.opted_out FROM visits v JOIN customers c ON c.id=v.customer_id WHERE v.id=%s',(vid,)).fetchone()

def record(vid,response):
    with connect() as c: c.execute('INSERT INTO call_responses(visit_id,response) VALUES (%s,%s)',(vid,response))

def allocate(c,old):
    w=c.execute('SELECT w.customer_id FROM waiting_list w JOIN customers u ON u.id=w.customer_id WHERE NOT w.allocated AND NOT u.opted_out AND (w.preferred_slot IS NULL OR w.preferred_slot=%s) ORDER BY priority FOR UPDATE OF w SKIP LOCKED LIMIT 1',(old['slot'],)).fetchone()
    if w:
        c.execute("INSERT INTO visits(customer_id,technician_id,visit_date,slot,status) VALUES (%s,%s,%s,%s,'pending')",(w['customer_id'],old['technician_id'],old['visit_date'],old['slot']))
        c.execute('UPDATE waiting_list SET allocated=true WHERE customer_id=%s',(w['customer_id'],))
        return f" Waiting customer {w['customer_id']} offered freed slot; confirmation pending."
    return ' No eligible waiting customer.'

def decide(vid,action,slot=None):
    with connect() as c:
        # Serialize schedule mutations; unique indexes also enforce integrity.
        c.execute('SELECT pg_advisory_xact_lock(42)')
        old=c.execute('SELECT * FROM visits WHERE id=%s FOR UPDATE',(vid,)).fetchone()
        if old['status'] not in ('pending','confirmed','handoff'): return 'Visit already closed.',False
        if action=='opt_out':
            c.execute('UPDATE customers SET opted_out=true WHERE id=%s',(old['customer_id'],))
            return 'Opt-out saved; no further calls. Existing booking requires human review.',True
        if action=='cancel':
            c.execute("UPDATE visits SET status='cancelled' WHERE id=%s",(vid,))
            return 'Visit cancelled.'+allocate(c,old),False
        if action=='book':
            if slot==old['slot'].strftime('%H:%M'):
                c.execute("UPDATE visits SET status='confirmed' WHERE id=%s",(vid,)); return 'Original slot confirmed.',False
            tech=c.execute("SELECT id FROM technicians t WHERE NOT EXISTS(SELECT 1 FROM visits v WHERE v.technician_id=t.id AND v.visit_date=%s AND v.slot=%s AND v.status IN ('pending','confirmed','handoff')) ORDER BY id LIMIT 1",(old['visit_date'],slot)).fetchone()
            if not tech:
                free=c.execute("SELECT DISTINCT s.slot FROM (VALUES ('09:00'::time),('11:00'::time),('14:00'::time),('16:00'::time)) s(slot) CROSS JOIN technicians t WHERE NOT EXISTS(SELECT 1 FROM visits v WHERE v.technician_id=t.id AND v.visit_date=%s AND v.slot=s.slot AND v.status IN ('pending','confirmed','handoff')) ORDER BY s.slot",(old['visit_date'],)).fetchall()
                return 'Requested slot full. Alternatives: '+(', '.join(x['slot'].strftime('%H:%M') for x in free) or 'none')+'. Human follow-up; original slot retained.',True
            c.execute("UPDATE visits SET status='rescheduled' WHERE id=%s",(vid,))
            c.execute("INSERT INTO visits(customer_id,technician_id,visit_date,slot,status) VALUES (%s,%s,%s,%s,'confirmed')",(old['customer_id'],tech['id'],old['visit_date'],slot))
            return 'New slot confirmed.'+allocate(c,old),False
        c.execute("UPDATE visits SET status='handoff' WHERE id=%s",(vid,))
        return 'Original slot retained pending human review.',True

if __name__=='__main__': seed(); print('Mock database initialized')
