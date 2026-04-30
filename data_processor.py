"""
자산운용 보고서 생성을 위한 데이터 전처리 모듈
"""
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Any


def load_excel_data(file_path: str) -> pd.DataFrame:
    """엑셀 파일을 로드합니다"""
    df = pd.read_excel(file_path)
    # 첫 번째 행(헤더 행)은 건너뛰기
    df = df.dropna(subset=['No'])
    return df


def get_portfolio_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """포트폴리오 현황 요약"""
    # 운용사별 통계
    asset_manager_stats = df.groupby('운용사명').agg({
        '종목명': 'count',
        '펀드\n보유수량': 'sum'
    }).rename(columns={'종목명': '종목수', '펀드\n보유수량': '총보유수량'})
    
    # 공시 유형별 통계
    disclosure_stats = df.groupby('공시Type').agg({
        '종목명': 'count',
        '펀드\n보유수량': 'sum'
    }).rename(columns={'종목명': '건수', '펀드\n보유수량': '총보유수량'})
    
    # 기업 행동 유형별 분류
    stock_split_funds = df[df['공시Type'] == 'Stock Split']
    cash_dividend_funds = df[df['공시Type'] == 'Cash Dividend']
    
    return {
        '총_펀드수': len(df),
        '운용사별_통계': asset_manager_stats.to_dict(),
        '공시유형별_통계': disclosure_stats.to_dict(),
        '스톡스플릿_건수': len(stock_split_funds),
        '현금배당_건수': len(cash_dividend_funds)
    }


def get_corporate_action_details(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """기업 행동 조정 내역"""
    details = []
    
    for _, row in df.iterrows():
        detail = {
            'No': int(row['No']) if pd.notna(row['No']) else None,
            '운용사명': row['운용사명'],
            '펀드코드': row['펀드코드'],
            '종목명': row['종목명'],
            '공시Type': row['공시Type'],
            'B.B_Ticker': row['B.B Ticker'],
            'Effective_Date': row['Effective\nDate'],
            'Announce_Date': row['Announce\nDate'],
            '보유수량': row['펀드\n보유수량'],
            'PDF바스켓_보유수량': row['PDF바스켓 보유수량'],
            '거래통화': row['거래\n통화'],
            '상세내역': row['DeTails'] if pd.notna(row.get('DeTails')) else None
        }
        details.append(detail)
    
    return details


def analyze_stock_split(df: pd.DataFrame) -> Dict[str, Any]:
    """스톡스플릿 분석"""
    stock_split = df[df['공시Type'] == 'Stock Split']
    
    # 종목별 스톡스플릿 정보
    stock_split_by_ticker = stock_split.groupby(['종목명', 'B.B Ticker']).agg({
        'No': 'count',
        '펀드\n보유수량': 'sum'
    }).rename(columns={'No': '적용펀드수', '펀드\n보유수량': '총보유수량'})
    
    return {
        '총_스톡스플릿_건수': len(stock_split),
        '종목별_분류': stock_split_by_ticker.to_dict()
    }


def analyze_cash_dividend(df: pd.DataFrame) -> Dict[str, Any]:
    """현금배당 분석"""
    cash_div = df[df['공시Type'] == 'Cash Dividend']
    
    # 종목별 현금배당 정보
    cash_div_by_ticker = cash_div.groupby(['종목명', 'B.B Ticker']).agg({
        'No': 'count',
        '펀드\n보유수량': 'sum',
        'PDF바스켓 보유수량': 'sum'
    }).rename(columns={'No': '적용펀드수', '펀드\n보유수량': '총보유수량', 'PDF바스켓 보유수량': '총배당액'})
    
    return {
        '총_현금배당_건수': len(cash_div),
        '종목별_분류': cash_div_by_ticker.to_dict()
    }


def generate_portfolio_report(df: pd.DataFrame) -> str:
    """포트폴리오 현황 보고서 텍스트 생성"""
    summary = get_portfolio_summary(df)
    
    report = f"""
=== 포트폴리오 현황 ===

1. 전체 개요
- 총 공시 건수: {summary['총_펀드수']}건
- 스톡스플릿: {summary['스톡스플릿_건수']}건
- 현금배당: {summary['현금배당_건수']}건

2. 운용사별 현황
"""
    
    for manager, stats in summary['운용사별_통계'].items():
        report += f"\n- {manager}: {stats['종목수']}개 종목, 보유수량 합계 {stats['총보유수량']:,.0f}"
    
    return report


def generate_corporate_action_report(df: pd.DataFrame) -> str:
    """기업 행동 조정 내역 보고서 텍스트 생성"""
    stock_split = df[df['공시Type'] == 'Stock Split']
    cash_div = df[df['공시Type'] == 'Cash Dividend']
    
    report = f"""
=== 기업 행동 조정 내역 ===

1. Stock Split (주식 분할)
- 총 건수: {len(stock_split)}건
"""
    
    if len(stock_split) > 0:
        report += "\n주요 분할 대상:\n"
        for ticker in stock_split['종목명'].unique():
            count = len(stock_split[stock_split['종목명'] == ticker])
            total_qty = stock_split[stock_split['종목명'] == ticker]['펀드\n보유수량'].sum()
            report += f"  - {ticker}: {count}개 펀드에 영향, 총 보유수량 {total_qty:,.0f}\n"
    
    report += f"""
2. Cash Dividend (현금배당)
- 총 건수: {len(cash_div)}건
"""
    
    if len(cash_div) > 0:
        report += "\n주요 배당 대상:\n"
        for ticker in cash_div['종목명'].unique():
            count = len(cash_div[cash_div['종목명'] == ticker])
            total_qty = cash_div[cash_div['종목명'] == ticker]['펀드\n보유수량'].sum()
            report += f"  - {ticker}: {count}개 펀드에 영향, 총 보유수량 {total_qty:,.0f}\n"
    
    return report


if __name__ == "__main__":
    # 테스트
    df = load_excel_data('c:/Users/lovep/OneDrive/Desktop/practice/[P7] Exercise/exam.xlsx')
    print(generate_portfolio_report(df))
    print(generate_corporate_action_report(df))