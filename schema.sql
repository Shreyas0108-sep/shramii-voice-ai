CREATE TABLE IF NOT EXISTS customers(id integer PRIMARY KEY, name text NOT NULL, opted_out boolean DEFAULT false);
CREATE TABLE IF NOT EXISTS technicians(id integer PRIMARY KEY, name text NOT NULL);
CREATE TABLE IF NOT EXISTS visits(id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, customer_id integer REFERENCES customers, technician_id integer REFERENCES technicians, visit_date date NOT NULL, slot time NOT NULL, status text NOT NULL CHECK(status IN ('pending','confirmed','cancelled','rescheduled','waiting','handoff')));
CREATE UNIQUE INDEX IF NOT EXISTS unique_active_slot ON visits(technician_id,visit_date,slot) WHERE status IN ('pending','confirmed','handoff');
CREATE UNIQUE INDEX IF NOT EXISTS unique_active_customer ON visits(customer_id,visit_date) WHERE status IN ('pending','confirmed','handoff');
CREATE TABLE IF NOT EXISTS waiting_list(customer_id integer PRIMARY KEY REFERENCES customers, priority integer NOT NULL, preferred_slot time, allocated boolean DEFAULT false);
CREATE TABLE IF NOT EXISTS call_responses(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, visit_id integer REFERENCES visits, response text NOT NULL, created_at timestamptz DEFAULT now());
CREATE OR REPLACE VIEW final_schedule AS SELECT v.id,c.name AS customer,t.name AS technician,v.visit_date,v.slot,v.status FROM visits v JOIN customers c ON c.id=v.customer_id JOIN technicians t ON t.id=v.technician_id WHERE v.status IN ('pending','confirmed','handoff');
