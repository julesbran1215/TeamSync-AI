import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title='TeamSync AI | Workplace Insights', page_icon='🤝', layout='wide')
st.title('🤝 TeamSync AI')
st.caption('Personality preferences • Measured outcomes • Better collaboration | Demo with synthetic data')
st.info('Personality labels are self-reported preferences, not validated predictors of job performance. Do not use this prototype for hiring, promotion, compensation, or disciplinary decisions.')

@st.cache_data
def demo_data():
    return pd.DataFrame([
        ['Avery','Product','INFP','9w1',82,76,4.4,'Written updates','Quiet focus time'],
        ['Jordan','Product','ENTJ','3w2',88,71,3.8,'Direct meetings','Clear ownership'],
        ['Morgan','Engineering','INTJ','5w6',91,80,4.1,'Async documentation','Uninterrupted blocks'],
        ['Riley','Engineering','ENFP','7w6',79,90,4.6,'Brainstorming','Creative collaboration'],
        ['Taylor','Operations','ISFJ','2w1',87,84,4.7,'Supportive check-ins','Predictable priorities'],
        ['Casey','Operations','ESTP','8w7',83,75,3.9,'Short live syncs','Fast decisions'],
        ['Quinn','Customer Success','ESFJ','2w3',86,92,4.5,'Regular check-ins','Shared goals'],
        ['Sage','Customer Success','INTP','5w4',81,78,4.2,'Written updates','Flexible problem-solving'],
    ], columns=['Employee','Department','MBTI preference','Enneagram preference','Goal completion (%)','Collaboration pulse (%)','Engagement (1–5)','Communication preference','Support preference'])

df = demo_data()
with st.sidebar:
    st.header('Explore')
    department = st.selectbox('Department', ['All', *sorted(df['Department'].unique())])
    st.caption('All names and scores are fictional.')
view = df if department == 'All' else df[df['Department'] == department]

t1,t2,t3 = st.tabs(['📊 Overview','🧩 Work styles','🤝 Relationship lab'])
with t1:
    a,b,c = st.columns(3)
    a.metric('Demo employees',len(view))
    b.metric('Average goal completion',f"{view['Goal completion (%)'].mean():.1f}%")
    c.metric('Average collaboration pulse',f"{view['Collaboration pulse (%)'].mean():.1f}%")
    st.plotly_chart(px.bar(view,x='Employee',y='Goal completion (%)',color='Department',title='Goal completion — illustrative, not personality-derived'),use_container_width=True)
    st.dataframe(view[['Employee','Department','Goal completion (%)','Collaboration pulse (%)','Engagement (1–5)']],hide_index=True,use_container_width=True)
with t2:
    st.write('These are voluntary self-described preferences. They should not be treated as abilities or limitations.')
    st.dataframe(view[['Employee','MBTI preference','Enneagram preference','Communication preference','Support preference']],hide_index=True,use_container_width=True)
    st.plotly_chart(px.scatter(view,x='Goal completion (%)',y='Collaboration pulse (%)',hover_name='Employee',color='Department',title='Work outcomes and collaboration (no personality-based predictions)'),use_container_width=True)
with t3:
    names = view['Employee'].tolist()
    if len(names) < 2:
        st.warning('Choose All departments to compare two people.')
    else:
        person_a = st.selectbox('Team member A',names,index=0)
        person_b = st.selectbox('Team member B',names,index=1)
        if person_a == person_b:
            st.warning('Choose two different team members.')
        else:
            a = view.set_index('Employee').loc[person_a]
            b = view.set_index('Employee').loc[person_b]
            st.write(f"**{person_a}:** {a['Communication preference']} · prefers {a['Support preference'].lower()}")
            st.write(f"**{person_b}:** {b['Communication preference']} · prefers {b['Support preference'].lower()}")
            st.success('Suggested experiment: ask both people to agree on meeting format, response times, and a shared definition of done. Check in after two weeks to see whether collaboration feels easier.')
            st.write('Conversation prompts: What communication format helps you do your best work? When should we escalate blockers? What support would you like from me?')

st.divider()
st.caption('Prototype only. For real use: obtain informed consent, limit access to employee data, allow opting out, and validate metrics for each role. Avoid personality-based employment decisions.')
