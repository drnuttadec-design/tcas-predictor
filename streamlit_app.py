"""
TCAS Admission Probability Predictor - Streamlit Web App
เว็บแอปทำนายโอกาสเข้าคณะ TCAS
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime

# ========================================
# Configuration
# ========================================

st.set_page_config(
    page_title="ทำนายโอกาส TCAS",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========================================
# Custom CSS
# ========================================

st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
    }
    .score-card {
        padding: 1.5rem;
        border-radius: 10px;
        background: white;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    .probability-high {
        color: #10b981;
        font-size: 2rem;
        font-weight: bold;
    }
    .probability-medium {
        color: #f59e0b;
        font-size: 2rem;
        font-weight: bold;
    }
    .probability-low {
        color: #ef4444;
        font-size: 2rem;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# ========================================
# Data Loading
# ========================================

@st.cache_data
def load_sample_data():
    """โหลดข้อมูลตัวอย่าง"""
    data = {
        'university': [
            'จุฬาลงกรณ์มหาวิทยาลัย',
            'จุฬาลงกรณ์มหาวิทยาลัย', 
            'มหาวิทยาลัยเกษตรศาสตร์',
            'มหาวิทยาลัยมหิดล',
            'มหาวิทยาลัยธรรมศาสตร์'
        ],
        'faculty': [
            'คณะวิศวกรรมศาสตร์',
            'คณะพาณิชยศาสตร์และการบัญชี',
            'คณะวิศวกรรมศาสตร์',
            'คณะแพทยศาสตร์',
            'คณะนิติศาสตร์'
        ],
        'major': [
            'วิศวกรรมคอมพิวเตอร์',
            'บัญชีบัณฑิต',
            'วิศวกรรมคอมพิวเตอร์',
            'แพทยศาสตร์',
            'นิติศาสตร์'
        ],
        'min_score': [72.49, 74.59, 57.47, 85.50, 67.84],
        'max_score': [90.42, 95.33, 68.68, 98.50, 81.57],
        'seats': [65, 240, 40, 200, 125],
        'applicants': [579, 3103, 2189, 5000, 1294]
    }
    return pd.DataFrame(data)

# ========================================
# Helper Functions
# ========================================

def calculate_total_score(tgat, tpat1, tpat2, tpat3, tpat4, gpax, weights):
    """คำนวณคะแนนรวมตามน้ำหนัก"""
    total = (
        tgat * weights['tgat'] +
        tpat1 * weights['tpat1'] +
        tpat2 * weights['tpat2'] +
        tpat3 * weights['tpat3'] +
        tpat4 * weights['tpat4'] +
        gpax * weights['gpax']
    )
    return total / sum(weights.values()) * 100

def calculate_probability(user_score, min_score, max_score):
    """คำนวณโอกาสติดจากคะแนน"""
    median_score = (min_score + max_score) / 2
    
    if user_score >= median_score:
        # อยู่เหนือ Median → โอกาสสูง 50-95%
        probability = 50 + ((user_score - median_score) / (max_score - median_score)) * 45
    elif user_score >= min_score:
        # อยู่ระหว่าง min-median → โอกาสปานกลาง 10-50%
        probability = 10 + ((user_score - min_score) / (median_score - min_score)) * 40
    else:
        # ต่ำกว่า min → โอกาสต่ำ 0-10%
        probability = max(0, (user_score / min_score) * 10)
    
    return min(95, max(5, probability))

def get_probability_color(probability):
    """กำหนดสีตามระดับโอกาส"""
    if probability >= 70:
        return "high"
    elif probability >= 40:
        return "medium"
    else:
        return "low"

def get_recommendation(probability):
    """ให้คำแนะนำตามโอกาส"""
    if probability >= 70:
        return "✅ โอกาสสูง - แนะนำให้ใส่อันดับต้นๆ"
    elif probability >= 40:
        return "⚠️ โอกาสปานกลาง - ควรมีตัวเลือกสำรอง"
    else:
        return "⛔ โอกาสต่ำ - แนะนำพิจารณาคณะอื่น"

# ========================================
# Main App
# ========================================

def main():
    # Header
    st.markdown('<h1 class="main-header">🎓 ทำนายโอกาสติด TCAS</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    <div style='text-align: center; color: #666; margin-bottom: 2rem;'>
        ระบบทำนายโอกาสเข้าคณะจากคะแนน TGAT/TPAT อิงจากข้อมูลย้อนหลัง TCAS67
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar - Input
    with st.sidebar:
        st.header("📝 กรอกคะแนนของคุณ")
        
        st.subheader("คะแนนสอบ")
        tgat = st.number_input("TGAT", 0.0, 300000.0, 286788.0, 1000.0, 
                               help="คะแนน TGAT เต็ม 300,000")
        
        col1, col2 = st.columns(2)
        with col1:
            tpat1 = st.number_input("TPAT1", 0.0, 100000.0, 40170.0, 100.0)
            tpat2 = st.number_input("TPAT2", 0.0, 100000.0, 44139.0, 100.0)
        with col2:
            tpat3 = st.number_input("TPAT3", 0.0, 100000.0, 59184.0, 100.0)
            tpat4 = st.number_input("TPAT4", 0.0, 100000.0, 52013.0, 100.0)
        
        gpax = st.number_input("GPAX", 0.0, 4.0, 3.8, 0.01, 
                               help="เกรดเฉลี่ยสะสม")
        
        st.markdown("---")
        
        st.subheader("⚖️ น้ำหนักคะแนน")
        st.caption("ปรับน้ำหนักตามคณะที่สนใจ")
        
        weights = {
            'tgat': st.slider("TGAT", 0, 100, 30) / 100,
            'tpat1': st.slider("TPAT1", 0, 100, 15) / 100,
            'tpat2': st.slider("TPAT2", 0, 100, 15) / 100,
            'tpat3': st.slider("TPAT3", 0, 100, 15) / 100,
            'tpat4': st.slider("TPAT4", 0, 100, 15) / 100,
            'gpax': st.slider("GPAX", 0, 100, 10) / 100
        }
        
        st.info(f"รวมน้ำหนัก: {sum(weights.values())*100:.0f}%")
    
    # Main Content
    df = load_sample_data()
    
    # คำนวณคะแนนรวม
    user_total_score = calculate_total_score(tgat, tpat1, tpat2, tpat3, tpat4, gpax, weights)
    
    # แสดงคะแนนรวม
    st.markdown("### 📊 คะแนนรวมของคุณ")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("คะแนนรวม", f"{user_total_score:.2f}")
    with col2:
        st.metric("TGAT", f"{tgat:,.0f}")
    with col3:
        st.metric("GPAX", f"{gpax:.2f}")
    with col4:
        avg_tpat = (tpat1 + tpat2 + tpat3 + tpat4) / 4
        st.metric("TPAT เฉลี่ย", f"{avg_tpat:,.0f}")
    
    st.markdown("---")
    
    # ทำนายโอกาสสำหรับทุกคณะ
    st.markdown("### 🎯 โอกาสติดแต่ละคณะ")
    
    results = []
    for idx, row in df.iterrows():
        probability = calculate_probability(
            user_total_score,
            row['min_score'],
            row['max_score']
        )
        
        results.append({
            'university': row['university'],
            'faculty': row['faculty'],
            'major': row['major'],
            'probability': probability,
            'min_score': row['min_score'],
            'max_score': row['max_score'],
            'seats': row['seats'],
            'applicants': row['applicants'],
            'competition': row['applicants'] / row['seats']
        })
    
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values('probability', ascending=False)
    
    # แสดงผลแต่ละคณะ
    for idx, result in results_df.iterrows():
        with st.expander(
            f"**{result['university']}** - {result['faculty']} ({result['major']}) - "
            f"โอกาส: {result['probability']:.1f}%",
            expanded=(idx == 0)
        ):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                # Gauge Chart
                fig = go.Figure(go.Indicator(
                    mode = "gauge+number+delta",
                    value = result['probability'],
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    title = {'text': "โอกาสติด (%)"},
                    delta = {'reference': 50},
                    gauge = {
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 40], 'color': "#fee2e2"},
                            {'range': [40, 70], 'color': "#fef3c7"},
                            {'range': [70, 100], 'color': "#d1fae5"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': result['probability']
                        }
                    }
                ))
                fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown(f"""
                **📊 สถิติ:**
                - คะแนนต่ำสุด: `{result['min_score']:.2f}`
                - คะแนนสูงสุด: `{result['max_score']:.2f}`
                - คะแนนกลาง: `{(result['min_score'] + result['max_score'])/2:.2f}`
                
                **👥 การแข่งขัน:**
                - ที่นั่งรับ: `{result['seats']:.0f}`
                - ผู้สมัคร: `{result['applicants']:.0f}`
                - อัตราส่วน: `{result['competition']:.1f}:1`
                
                **💡 คำแนะนำ:**
                {get_recommendation(result['probability'])}
                """)
    
    st.markdown("---")
    
    # Comparison Chart
    st.markdown("### 📈 เปรียบเทียบโอกาสทุกคณะ")
    
    fig = px.bar(
        results_df,
        x='probability',
        y='faculty',
        orientation='h',
        title='โอกาสติดแต่ละคณะ (%)',
        labels={'probability': 'โอกาส (%)', 'faculty': 'คณะ'},
        color='probability',
        color_continuous_scale=['red', 'yellow', 'green'],
        text='probability'
    )
    fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Score Distribution
    st.markdown("### 📊 การกระจายคะแนนของคุณ")
    
    score_data = pd.DataFrame({
        'วิชา': ['TGAT', 'TPAT1', 'TPAT2', 'TPAT3', 'TPAT4', 'GPAX (×25)'],
        'คะแนน': [tgat/3000, tpat1/1000, tpat2/1000, tpat3/1000, tpat4/1000, gpax*25]
    })
    
    fig = px.bar(
        score_data,
        x='วิชา',
        y='คะแนน',
        title='คะแนนแต่ละวิชา (ปรับสเกล)',
        color='คะแนน',
        color_continuous_scale='Blues'
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #999; padding: 2rem;'>
        <p><strong>⚠️ ข้อจำกัดความรับผิดชอบ</strong></p>
        <p>ระบบนี้เป็นเพียงการประมาณการจากข้อมูลย้อนหลัง ไม่ใช่การรับรอง<br/>
        โปรดใช้เป็นข้อมูลประกอบการตัดสินใจเท่านั้น</p>
        <p>📅 ข้อมูลอิงจาก TCAS67 (2024) | สร้างด้วย Streamlit + Python</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
