import streamlit as st
import db
from agent import run
st.set_page_config(page_title='Repair Voice AI',layout='wide')
st.title('Repair Voice AI — text simulation')
st.caption('Mock data only. No real phone calls.')
if st.sidebar.button('Reset mock data'):
    db.seed(); st.session_state.pop('result',None); st.success('Reset complete')
st.subheader('Tomorrow’s schedule')
st.dataframe(db.schedule(),use_container_width=True)
with st.form('call'):
    vid=st.number_input('Visit ID',min_value=1,value=1,step=1)
    st.write('Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.')
    key=st.text_input('Key (leave blank for no answer)',value='1')
    reply=st.text_area('Customer reply (Hindi / English)')
    submit=st.form_submit_button('Simulate call')
if submit:
    try: st.session_state.result=run(int(vid),key,reply)
    except Exception as e: st.error(f'Run failed: {e}')
if 'result' in st.session_state:
    r=st.session_state.result; st.write(r['message']); st.write(r['reason']); st.write(r.get('faq_answer','')); st.json(r)
st.subheader('Updated schedule'); st.dataframe(db.schedule(),use_container_width=True)
st.subheader('Human handoff queue'); st.json(list(db.logs().find({'handoff':True},{'_id':0})))
