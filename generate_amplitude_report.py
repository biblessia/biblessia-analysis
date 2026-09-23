#!/usr/bin/env python3
"""Amplitude 데이터를 Excel로 내보내기"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

# 내보내기 폴더 설정
EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")

# 데이터 정의 (Amplitude에서 가져온 데이터 - 2026-09-23 업데이트, 글로벌 기준 / 마지막 미완성주(09-21) 제외)
WAU_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14"],
    "values": [2985,2945,3000,3047,2993,3146,3039,3036,3092,3101,3069,3087,3148,3583,3622,3627,3782,3953,3743,3653,3588,3688,3874,3945,3992,4422,4232,4207]
}

# WAU 지역별 분석 (한국 vs 한국 외) - 한국: country is South Korea / 한국 외: country is not South Korea
WAU_BY_REGION_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14"],
    "korea": [2924,2890,2928,2982,2928,3078,2982,2976,2997,2989,2960,2971,3034,3450,3489,3477,3635,3791,3578,3474,3416,3515,3696,3775,3851,4255,4060,4010],
    "non_korea": [76,86,96,89,88,93,84,91,121,138,131,144,134,154,154,195,197,204,214,222,219,233,230,219,190,191,209,238]
}

NAU_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14"],
    "values": [508,361,316,329,359,272,236,312,248,289,225,279,278,612,511,433,515,397,349,254,304,298,362,409,327,440,452,373]
}

# 리텐션: N-Day 방식, Last 16 Weeks / 글로벌. 최신 미완성 코호트(Sep 21)는 최신 주 진행 중이라 Week 0만 존재.
RETENTION_DATA = [
    ["Segment", "Start Date", "Users", "Week 0", "Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6", "Week 7", "Week 8", "Week 9", "Week 10", "Week 11", "Week 12", "Week 13", "Week 14", "Week 15", "Week 16"],
    ["Global", "Overall", "Retained", 6082, 2873, 2290, 1947, 1575, 1375, 1198, 1033, 937, 845, 677, 538, 413, 276, 93, 56, 11],
    ["Global", "Overall", "Retained %", "100.0%", "50.17%", "43.56%", "40.12%", "35.21%", "33.73%", "31.68%", "29.63%", "29.16%", "28.98%", "26.72%", "26.53%", "26.68%", "24.82%", "22.3%", "20.14%", "3.96%"],
    ["Global", "Sep 21, 2026", 130, 129],
    ["Global", "Sep 14, 2026", 373, 373, 48],
    ["Global", "Sep 07, 2026", 452, 452, 212, 76],
    ["Global", "Aug 31, 2026", 440, 440, 212, 175, 49],
    ["Global", "Aug 24, 2026", 327, 327, 165, 138, 113, 45],
    ["Global", "Aug 17, 2026", 409, 409, 226, 187, 163, 137, 35],
    ["Global", "Aug 10, 2026", 362, 362, 148, 149, 130, 107, 96, 25],
    ["Global", "Aug 03, 2026", 298, 298, 134, 113, 102, 88, 75, 59, 12],
    ["Global", "Jul 27, 2026", 304, 304, 138, 133, 117, 105, 107, 89, 71, 15],
    ["Global", "Jul 20, 2026", 254, 254, 124, 101, 97, 88, 88, 80, 72, 63, 20],
    ["Global", "Jul 13, 2026", 349, 349, 181, 144, 118, 106, 104, 101, 96, 90, 75, 25],
    ["Global", "Jul 06, 2026", 397, 397, 221, 180, 172, 157, 147, 134, 128, 123, 119, 100, 26],
    ["Global", "Jun 29, 2026", 515, 515, 264, 214, 197, 180, 179, 170, 152, 144, 147, 123, 102, 28],
    ["Global", "Jun 22, 2026", 433, 433, 237, 187, 183, 155, 153, 146, 134, 118, 135, 110, 97, 89, 16],
    ["Global", "Jun 15, 2026", 511, 511, 266, 242, 237, 206, 189, 184, 177, 170, 169, 172, 153, 148, 125, 39],
    ["Global", "Jun 08, 2026", 612, 612, 272, 275, 247, 213, 182, 176, 166, 168, 151, 148, 167, 148, 152, 119, 17],
    ["Global", "Jun 01, 2026", 278, 278, 159, 127, 124, 114, 110, 93, 77, 88, 82, 79, 75, 85, 65, 69, 56, 11],
]

# 후원 (Sponsorship) — Amplitude 결제 이벤트, 주간 (2026-09-23 업데이트 / 마지막 미완성주(09-21) 제외)
# purchases  = "Action - Sponsorship Purchase" 이벤트 총수 (일시+정기 결제 완료)
# sub_starts = "Action - Subscription Start" 이벤트 총수 (정기후원 시작 — 정기 상품은 2026-08-01 개통)
SPONSORSHIP_WEEKLY_DATA = {
    "dates": ["2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14"],
    "purchases": [36,55,21,19,15,13,9,9,5,3,14,13,8,13,18,15,7,10,6,21,8,16,13,22,24],
    "sub_starts": [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,1,4,4,7,2,8,9]
}

# 월별 총매출 (RevenueCat, KRW, gross revenue — 2026-09-23 업데이트)
# 4월은 런칭월 스파이크. 마지막 달은 부분 집계(해당 월 1일~어제).
SPONSORSHIP_REVENUE_DATA = {
    "months": ["2026-04","2026-05","2026-06","2026-07","2026-08","2026-09"],
    "values": [2349349,544076,668686,647396,696805,763155],
    "partial_last": "2026-09-01 ~ 2026-09-22"
}

# 후원 요약 (RevenueCat 대시보드 기준, 2026-09-23)
SPONSORSHIP_SUMMARY_DATA = [
    ["Active Subscriptions", 42],
    ["MRR (KRW)", 385020],
    ["Revenue Last 28d (KRW)", 892996],
    ["As of", "2026-09-23"],
]

# 스타일 정의
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin')
)

def create_workbook():
    wb = Workbook()

    # Summary 시트
    ws_summary = wb.active
    ws_summary.title = "Summary"
    create_summary_sheet(ws_summary)

    # WAU 시트
    ws_wau = wb.create_sheet("WAU")
    create_timeseries_sheet(ws_wau, "Weekly Active Users (WAU)", WAU_DATA)

    # WAU 지역별 시트 (한국 vs 한국 외)
    ws_wau_region = wb.create_sheet("WAU by Region")
    create_region_sheet(ws_wau_region, "WAU by Region (Korea vs Non-Korea)", WAU_BY_REGION_DATA)

    # NAU 시트
    ws_nau = wb.create_sheet("NAU")
    create_timeseries_sheet(ws_nau, "Weekly New Active Users (NAU)", NAU_DATA)

    # Retention 시트
    ws_retention = wb.create_sheet("Weekly Retention")
    create_retention_sheet(ws_retention, RETENTION_DATA)

    # 후원 시트 3종
    ws_sp_weekly = wb.create_sheet("Sponsorship Weekly")
    create_sponsorship_weekly_sheet(ws_sp_weekly, SPONSORSHIP_WEEKLY_DATA)
    ws_sp_rev = wb.create_sheet("Sponsorship Revenue")
    create_sponsorship_revenue_sheet(ws_sp_rev, SPONSORSHIP_REVENUE_DATA)
    ws_sp_sum = wb.create_sheet("Sponsorship Summary")
    create_sponsorship_summary_sheet(ws_sp_sum, SPONSORSHIP_SUMMARY_DATA)

    return wb

def create_summary_sheet(ws):
    """Summary 시트 생성"""
    ws['A1'] = "Amplitude Report Summary"
    ws['A1'].font = Font(bold=True, size=16)
    ws.merge_cells('A1:D1')

    ws['A2'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws['A2'].font = Font(italic=True, color="666666")

    # 메트릭 테이블
    headers = ["Metric", "Latest Value", "Previous Week", "Change"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    # WAU
    latest_wau = WAU_DATA["values"][-1]
    prev_wau = WAU_DATA["values"][-2]
    wau_change = ((latest_wau - prev_wau) / prev_wau * 100) if prev_wau else 0

    ws.cell(row=5, column=1, value="WAU").border = BORDER
    ws.cell(row=5, column=2, value=latest_wau).border = BORDER
    ws.cell(row=5, column=3, value=prev_wau).border = BORDER
    ws.cell(row=5, column=4, value=f"{wau_change:+.1f}%").border = BORDER

    # NAU
    latest_nau = NAU_DATA["values"][-1]
    prev_nau = NAU_DATA["values"][-2]
    nau_change = ((latest_nau - prev_nau) / prev_nau * 100) if prev_nau else 0

    ws.cell(row=6, column=1, value="NAU").border = BORDER
    ws.cell(row=6, column=2, value=latest_nau).border = BORDER
    ws.cell(row=6, column=3, value=prev_nau).border = BORDER
    ws.cell(row=6, column=4, value=f"{nau_change:+.1f}%").border = BORDER

    # Week 1 Retention
    ws.cell(row=7, column=1, value="Week 1 Retention").border = BORDER
    ws.cell(row=7, column=2, value="50.17%").border = BORDER
    ws.cell(row=7, column=3, value="-").border = BORDER
    ws.cell(row=7, column=4, value="-").border = BORDER

    # 컬럼 너비 조정
    ws.column_dimensions['A'].width = 18
    ws.column_dimensions['B'].width = 15
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 12

def create_timeseries_sheet(ws, title, data):
    """시계열 데이터 시트 생성"""
    ws['A1'] = title
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:B1')

    # 헤더
    headers = ["Date", "Value"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    # 데이터
    for row, (date, value) in enumerate(zip(data["dates"], data["values"]), 4):
        ws.cell(row=row, column=1, value=date).border = BORDER
        ws.cell(row=row, column=2, value=value).border = BORDER

    # 컬럼 너비 조정
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 12

def create_region_sheet(ws, title, data):
    """지역별 비교 시계열 시트 생성 (한국 vs 한국 외)"""
    ws['A1'] = title
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:D1')

    headers = ["Date", "South Korea", "Non-Korea", "Non-Korea %"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    for row, (date, kr, non_kr) in enumerate(zip(data["dates"], data["korea"], data["non_korea"]), 4):
        total = kr + non_kr
        share = (non_kr / total * 100) if total else 0
        ws.cell(row=row, column=1, value=date).border = BORDER
        ws.cell(row=row, column=2, value=kr).border = BORDER
        ws.cell(row=row, column=3, value=non_kr).border = BORDER
        ws.cell(row=row, column=4, value=f"{share:.2f}%").border = BORDER

    for col, width in [('A', 15), ('B', 14), ('C', 14), ('D', 14)]:
        ws.column_dimensions[col].width = width


def create_retention_sheet(ws, data):
    """리텐션 시트 생성"""
    ws['A1'] = "Weekly Retention (Cohort Analysis)"
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:F1')

    # 도움말 섹션
    help_texts = [
        "[ 읽는 방법 ]",
        "• 각 행은 특정 주에 처음 방문한 사용자 그룹(코호트)입니다.",
        "• Week 0: 첫 방문 주에 활동한 사용자 수 (항상 100%)",
        "• Week 1, 2, 3...: 첫 방문 후 1주, 2주, 3주 뒤에 다시 돌아온 사용자 수",
        "• Overall 행: 전체 코호트의 평균 리텐션율",
        "",
        "예) Dec 22, 2025 코호트가 Week 2에 306명 → 12월 22일 주에 처음 온 465명 중 306명(65.8%)이 2주 후에도 활동"
    ]

    help_start_row = 3
    for i, text in enumerate(help_texts):
        cell = ws.cell(row=help_start_row + i, column=1, value=text)
        if i == 0:
            cell.font = Font(bold=True, color="4472C4")
        else:
            cell.font = Font(color="666666")
        ws.merge_cells(f'A{help_start_row + i}:G{help_start_row + i}')

    # 데이터 작성 (도움말 아래로 이동)
    data_start_row = help_start_row + len(help_texts) + 1
    for row_idx, row_data in enumerate(data, data_start_row):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = BORDER
            if row_idx == data_start_row:  # 헤더
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal='center')

    # 컬럼 너비 조정
    ws.column_dimensions['A'].width = 14
    ws.column_dimensions['B'].width = 14
    ws.column_dimensions['C'].width = 10
    for i in range(4, 21):
        ws.column_dimensions[get_column_letter(i)].width = 10

def create_sponsorship_weekly_sheet(ws, data):
    """후원 주간 결제 시트 (Amplitude 이벤트)"""
    ws['A1'] = "Sponsorship Weekly (Amplitude)"
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:C1')

    headers = ["Date", "Purchases", "Sub Starts"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    for row, (date, p, s) in enumerate(zip(data["dates"], data["purchases"], data["sub_starts"]), 4):
        ws.cell(row=row, column=1, value=date).border = BORDER
        ws.cell(row=row, column=2, value=p).border = BORDER
        ws.cell(row=row, column=3, value=s).border = BORDER

    for col, width in [('A', 15), ('B', 12), ('C', 12)]:
        ws.column_dimensions[col].width = width

def create_sponsorship_revenue_sheet(ws, data):
    """월별 총매출 시트 (RevenueCat, KRW)"""
    ws['A1'] = "Monthly Revenue (RevenueCat, KRW)"
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:B1')

    headers = ["Month", "Revenue"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    for row, (month, value) in enumerate(zip(data["months"], data["values"]), 4):
        ws.cell(row=row, column=1, value=month).border = BORDER
        ws.cell(row=row, column=2, value=value).border = BORDER

    note_row = 4 + len(data["months"]) + 1
    ws.cell(row=note_row, column=1, value=f"Partial last month: {data['partial_last']}")
    ws.cell(row=note_row, column=1).font = Font(italic=True, color="666666")

    for col, width in [('A', 12), ('B', 14)]:
        ws.column_dimensions[col].width = width

def create_sponsorship_summary_sheet(ws, data):
    """후원 요약 시트 (RevenueCat 대시보드 값)"""
    ws['A1'] = "Sponsorship Summary (RevenueCat)"
    ws['A1'].font = Font(bold=True, size=14)
    ws.merge_cells('A1:B1')

    headers = ["Metric", "Value"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col, value=header)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = BORDER
        cell.alignment = Alignment(horizontal='center')

    for row, (metric, value) in enumerate(data, 4):
        ws.cell(row=row, column=1, value=metric).border = BORDER
        ws.cell(row=row, column=2, value=value).border = BORDER

    ws.column_dimensions['A'].width = 26
    ws.column_dimensions['B'].width = 16

def main():
    wb = create_workbook()

    # 폴더 생성 (없으면)
    os.makedirs(EXPORT_DIR, exist_ok=True)

    # 파일 저장
    today = datetime.now().strftime('%Y-%m-%d')
    filename = f'amplitude_report_{today}.xlsx'
    filepath = os.path.join(EXPORT_DIR, filename)
    wb.save(filepath)
    print(f"Excel file created: {filepath}")

if __name__ == "__main__":
    main()
