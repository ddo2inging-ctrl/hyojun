"""
자산운용 보고서 생성 Streamlit 앱
- LangGraph 파이프라인 사용
- PDF 내보내기 기능
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import os

from data_processor import load_excel_data, get_portfolio_summary, get_corporate_action_details
from report_pipeline import run_report_pipeline
from fpdf import FPDF


# 페이지 설정
st.set_page_config(
    page_title="자산운용 보고서 생성기",
    page_icon="📊",
    layout="wide"
)


# PDF 생성 클래스
class PDFReport(FPDF):
    def __init__(self):
        super().__init__()
        self.set_auto_page_break(auto=True, margin=15)
    
    def header(self):
        self.set_font('NanumGothic', 'B', 16)
        self.cell(0, 10, '자산운용 보고서', 0, 1, 'C')
        self.ln(5)
    
    def footer(self):
        self.set_y(-15)
        self.set_font('NanumGothic', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')


def create_pdf_report(report_text: str, filename: str = "asset_report.pdf") -> bytes:
    """PDF 보고서 생성"""
    pdf = PDFReport()
    pdf.add_page()
    
    # 폰트 설정 (기본 폰트 사용)
    pdf.set_font('Arial', '', 10)
    
    # 텍스트를 줄 단위로 분할하여 추가
    lines = report_text.split('\n')
    for line in lines:
        if line.strip():
            # 셀 너비를 페이지 너비에서 여백을 뺀 값으로 설정
            pdf.multi_cell(0, 5, line.strip())
        else:
            pdf.ln(2)
    
    return pdf.output(dest='S').encode('latin-1')


def main():
    # 타이틀
    st.title("📊 자산운용 보고서 생성기")
    st.markdown("---")
    
    # 사이드바 - 파일 업로드
    st.sidebar.header("📁 데이터 설정")
    
    # 엑셀 파일 경로 (기본값)
    default_path = "c:/Users/lovep/OneDrive/Desktop/practice/[P7] Exercise/exam.xlsx"
    excel_path = st.sidebar.text_input("엑셀 파일 경로", value=default_path)
    
    # 보고서 유형 선택
    report_type = st.sidebar.radio(
        "보고서 유형",
        options=[("A", "포트폴리오 현황 + 기업 행동"), ("B", "기업 행동 중심")],
        format_func=lambda x: x[1],
        index=0
    )[0]
    
    # 데이터 로드
    if st.sidebar.button("데이터 로드", type="primary"):
        try:
            df = load_excel_data(excel_path)
            st.session_state['data'] = df
            st.session_state['data_loaded'] = True
            st.sidebar.success(f"✅ 데이터 로드 완료: {len(df)}건")
        except Exception as e:
            st.sidebar.error(f"❌ 오류: {str(e)}")
    
    # 메인 영역
    if 'data_loaded' in st.session_state and st.session_state['data_loaded']:
        df = st.session_state['data']
        
        # 탭 구성
        tab1, tab2, tab3 = st.tabs(["📈 데이터 현황", "🔍 분석 결과", "📄 보고서 생성"])
        
        # 탭 1: 데이터 현황
        with tab1:
            st.subheader("📊 원본 데이터")
            st.dataframe(df, use_container_width=True)
            
            # 요약 통계
            st.subheader("📋 요약 통계")
            summary = get_portfolio_summary(df)
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("총 공시 건수", summary['총_펀드수'])
            with col2:
                st.metric("스톡스플릿 건수", summary['스톡스플릿_건수'])
            with col3:
                st.metric("현금배당 건수", summary['현금배당_건수'])
            with col4:
                st.metric("운용사 수", len(summary['운용사별_통계']))
        
        # 탭 2: 분석 결과
        with tab2:
            st.subheader("🔎 기업 행동 분석")
            
            # Stock Split 분석
            stock_split = df[df['공시Type'] == 'Stock Split']
            if len(stock_split) > 0:
                st.markdown("### 📌 Stock Split (주식 분할)")
                split_summary = stock_split.groupby('종목명').agg({
                    'No': 'count',
                    '펀드\n보유수량': 'sum'
                }).rename(columns={'No': '적용 펀드 수', '펀드\n보유수량': '총 보유 수량'})
                st.dataframe(split_summary, use_container_width=True)
            
            # Cash Dividend 분석
            cash_div = df[df['공시Type'] == 'Cash Dividend']
            if len(cash_div) > 0:
                st.markdown("### 💰 Cash Dividend (현금배당)")
                div_summary = cash_div.groupby('종목명').agg({
                    'No': 'count',
                    '펀드\n보유수량': 'sum',
                    'PDF바스켓 보유수량': 'sum'
                }).rename(columns={'No': '적용 펀드 수', '펀드\n보유수량': '총 보유 수량', 'PDF바스켓 보유수량': '총 배당액'})
                st.dataframe(div_summary, use_container_width=True)
        
        # 탭 3: 보고서 생성
        with tab3:
            st.subheader("📄 보고서 생성")
            
            if st.button("🚀 보고서 생성", type="primary"):
                with st.spinner("보고서 생성 중..."):
                    try:
                        # LangGraph 파이프라인 실행
                        report = run_report_pipeline(df, report_type=report_type)
                        st.session_state['report'] = report
                        st.success("✅ 보고서 생성 완료!")
                    except Exception as e:
                        st.error(f"❌ 보고서 생성 오류: {str(e)}")
            
            # 보고서 표시
            if 'report' in st.session_state:
                st.markdown("### 📑 생성된 보고서")
                st.text_area("보고서 내용", st.session_state['report'], height=400)
                
                # PDF 다운로드
                try:
                    pdf_bytes = create_pdf_report(st.session_state['report'])
                    st.download_button(
                        label="📥 PDF로 다운로드",
                        data=pdf_bytes,
                        file_name="asset_report.pdf",
                        mime="application/pdf"
                    )
                except Exception as e:
                    st.warning(f"⚠️ PDF 생성 오류: {str(e)}")
                    # 대안: 텍스트 파일로 다운로드
                    st.download_button(
                        label="📥 텍스트로 다운로드",
                        data=st.session_state['report'],
                        file_name="asset_report.txt",
                        mime="text/plain"
                    )
    else:
        # 데이터가 로드되지 않은 상태
        st.info("👈 사이드바에서 엑셀 파일 경로를 설정하고 '데이터 로드' 버튼을 클릭하세요.")
        
        # 샘플 데이터로 데모
        st.markdown("### 📌 데모: 샘플 데이터 미리보기")
        try:
            demo_df = load_excel_data(excel_path)
            st.dataframe(demo_df.head(10), use_container_width=True)
        except:
            st.warning("엑셀 파일을 찾을 수 없습니다.")


if __name__ == "__main__":
    load_dotenv()
    main()