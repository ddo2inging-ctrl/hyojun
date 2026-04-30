"""
LangGraph를 활용한 자산운용 보고서 생성 파이프라인
"""
from typing import TypedDict, List, Annotated
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import os


# 환경 변수 로드
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

# API 키가 없으면 직접 설정
if not os.environ.get('OPENAI_API_KEY'):
    os.environ['OPENAI_API_KEY'] = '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'


# 상태 정의
class ReportState(TypedDict):
    """보고서 생성 상태"""
    excel_data: pd.DataFrame
    portfolio_summary: dict
    corporate_action_summary: dict
    llm_analysis: str
    final_report: str
    report_type: str


# 노드 함수들
def load_data_node(state: ReportState) -> ReportState:
    """데이터 로드 노드"""
    df = state['excel_data']
    
    # 포트폴리오 요약
    asset_manager_stats = df.groupby('운용사명').agg({
        '종목명': 'count',
        '펀드\n보유수량': 'sum'
    }).rename(columns={'종목명': '종목수', '펀드\n보유수량': '총보유수량'})
    
    # 공시 유형별 통계
    disclosure_stats = df.groupby('공시Type').agg({
        '종목명': 'count',
        '펀드\n보유수량': 'sum'
    }).rename(columns={'종목명': '건수', '펀드\n보유수량': '총보유수량'})
    
    # 스톡스플릿/현금배당 분류
    stock_split = df[df['공시Type'] == 'Stock Split']
    cash_dividend = df[df['공시Type'] == 'Cash Dividend']
    
    state['portfolio_summary'] = {
        '총_공시건수': len(df),
        '운용사별_통계': asset_manager_stats.to_dict('index'),
        '스톡스플릿_건수': len(stock_split),
        '현금배당_건수': len(cash_dividend)
    }
    
    return state


def analyze_corporate_action_node(state: ReportState) -> ReportState:
    """기업 행동 분석 노드"""
    df = state['excel_data']
    
    # 스톡스플릿 분석
    stock_split = df[df['공시Type'] == 'Stock Split']
    stock_split_by_ticker = stock_split.groupby('종목명').agg({
        'No': 'count',
        '펀드\n보유수량': 'sum',
        'B.B Ticker': 'first'
    }).rename(columns={'No': '적용펀드수', '펀드\n보유수량': '총보유수량'})
    
    # 현금배당 분석
    cash_div = df[df['공시Type'] == 'Cash Dividend']
    cash_div_by_ticker = cash_div.groupby('종목명').agg({
        'No': 'count',
        '펀드\n보유수량': 'sum',
        'PDF바스켓 보유수량': 'sum'
    }).rename(columns={'No': '적용펀드수', '펀드\n보유수량': '총보유수량', 'PDF바스켓 보유수량': '총배당액'})
    
    state['corporate_action_summary'] = {
        '스톡스플릿': stock_split_by_ticker.to_dict('index'),
        '현금배당': cash_div_by_ticker.to_dict('index')
    }
    
    return state


def generate_llm_analysis_node(state: ReportState) -> ReportState:
    """LLM 분석 생성 노드"""
    llm = ChatOpenAI(model_name="gpt-4.1-mini", temperature=0.3)
    
    portfolio = state['portfolio_summary']
    corporate = state['corporate_action_summary']
    
    # 프롬프트 생성
    prompt = f"""
당신은 자산운용 전문가입니다. 다음 데이터를 기반으로 분석 보고서를 작성해 주세요.

[포트폴리오 현황]
- 총 공시 건수: {portfolio['총_공시건수']}건
- 스톡스플릿: {portfolio['스톡스플릿_건수']}건
- 현금배당: {portfolio['현금배당_건수']}건

[기업 행동 상세]
- Stock Split: {corporate.get('스톡스플릿', {})}
- Cash Dividend: {corporate.get('현금배당', {})}

요구사항:
1. 포트폴리오 현황 요약
2. 기업 행동별 영향 분석
3. 투자자 참고 사항
4. 결론 및 권고

한국어로 작성하고, 전문적인 어조로 작성해 주세요.
"""
    
    response = llm.invoke([HumanMessage(content=prompt)])
    state['llm_analysis'] = response.content
    
    return state


def generate_final_report_node(state: ReportState) -> ReportState:
    """최종 보고서 생성 노드"""
    portfolio = state['portfolio_summary']
    corporate = state['corporate_action_summary']
    llm_analysis = state['llm_analysis']
    report_type = state.get('report_type', 'A')
    
    # 날짜 포맷
    today = datetime.now().strftime('%Y년 %m월 %d일')
    
    if report_type == 'A':
        # 포트폴리오 중심
        report = f"""
================================================================================
                        자 산 운 용 보 고 서
================================================================================
보고서 작성일: {today}

================================================================================
1. 포트폴리오 현황 요약
================================================================================

■ 전체 개요
- 총 공시 건수: {portfolio['총_공시건수']}건
- Stock Split (주식 분할): {portfolio['스톡스플릿_건수']}건
- Cash Dividend (현금배당): {portfolio['현금배당_건수']}건

■ 운용사별 현황
"""
        for manager, stats in portfolio.get('운용사별_통계', {}).items():
            report += f"\n  [{manager}]\n"
            report += f"  - 보유 종목 수: {stats.get('종목수', 0)}개\n"
            report += f"  - 총 보유 수량: {stats.get('총보유수량', 0):,.0f}\n"
        
        report += f"""
================================================================================
2. 기업 행동별 영향 분석
================================================================================

■ Stock Split (주식 분할) 영향
"""
        for ticker, info in corporate.get('스톡스플릿', {}).items():
            report += f"\n  ▶ {ticker}\n"
            report += f"    - 적용 펀드 수: {info.get('적용펀드수', 0)}개\n"
            report += f"    - 총 보유 수량: {info.get('총보유수량', 0):,.0f}\n"
        
        report += f"""
■ Cash Dividend (현금배당) 영향
"""
        for ticker, info in corporate.get('현금배당', {}).items():
            report += f"\n  ▶ {ticker}\n"
            report += f"    - 적용 펀드 수: {info.get('적용펀드수', 0)}개\n"
            report += f"    - 총 보유 수량: {info.get('총보유수량', 0):,.0f}\n"
            report += f"    - 총 배당액: {info.get('총배당액', 0):,.2f}\n"
        
        report += f"""
================================================================================
3. LLM 분석 및 인사이트
================================================================================

{llm_analysis}

================================================================================
4. 결론
================================================================================

본 보고서는 포트폴리오 현황과 기업 행동에 따른 조정 내역을 종합적으로 분석한
것입니다. 투자 결정 시 본 보고서의 내용을 참고하시기 바랍니다.

================================================================================
"""
    else:
        # 기업 행동 중심
        report = f"""
================================================================================
                    기업 행동 조정 내역 보고서
================================================================================
보고서 작성일: {today}

================================================================================
1. Stock Split (주식 분할) 내역
================================================================================

"""
        for ticker, info in corporate.get('스톡스플릿', {}).items():
            report += f"■ {ticker}\n"
            report += f"  - 적용 펀드 수: {info.get('적용펀드수', 0)}개\n"
            report += f"  - 총 보유 수량: {info.get('총보유수량', 0):,.0f}\n\n"
        
        report += f"""
================================================================================
2. Cash Dividend (현금배당) 내역
================================================================================

"""
        for ticker, info in corporate.get('현금배당', {}).items():
            report += f"■ {ticker}\n"
            report += f"  - 적용 펀드 수: {info.get('적용펤️수', 0)}개\n"
            report += f"  - 총 보유 수량: {info.get('총보유수량', 0):,.0f}\n"
            report += f"  - 총 배당액: {info.get('총배당액', 0):,.2f}\n\n"
        
        report += f"""
================================================================================
3. LLM 분석 및 인사이트
================================================================================

{llm_analysis}

================================================================================
"""
    
    state['final_report'] = report
    return state


# 그래프 생성
def create_report_graph() -> StateGraph:
    """보고서 생성 그래프 생성"""
    graph = StateGraph(ReportState)
    
    # 노드 추가
    graph.add_node("load_data", load_data_node)
    graph.add_node("analyze_corporate", analyze_corporate_action_node)
    graph.add_node("generate_llm", generate_llm_analysis_node)
    graph.add_node("generate_final", generate_final_report_node)
    
    # 엣지 설정
    graph.set_entry_point("load_data")
    graph.add_edge("load_data", "analyze_corporate")
    graph.add_edge("analyze_corporate", "generate_llm")
    graph.add_edge("generate_llm", "generate_final")
    graph.add_edge("generate_final", END)
    
    return graph


def run_report_pipeline(excel_data: pd.DataFrame, report_type: str = 'A') -> str:
    """보고서 생성 파이프라인 실행"""
    graph = create_report_graph()
    compiled_graph = graph.compile()
    
    # 초기 상태
    initial_state = {
        'excel_data': excel_data,
        'portfolio_summary': {},
        'corporate_action_summary': {},
        'llm_analysis': '',
        'final_report': '',
        'report_type': report_type
    }
    
    # 파이프라인 실행
    result = compiled_graph.invoke(initial_state)
    
    return result['final_report']


if __name__ == "__main__":
    # 테스트
    from data_processor import load_excel_data
    
    df = load_excel_data('c:/Users/lovep/OneDrive/Desktop/practice/[P7] Exercise/exam.xlsx')
    report = run_report_pipeline(df, report_type='A')
    print(report)