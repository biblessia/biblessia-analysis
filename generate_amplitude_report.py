#!/usr/bin/env python3
"""Amplitude 데이터를 Excel로 내보내기"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

# 내보내기 폴더 설정
EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")

# 데이터 정의 (Amplitude에서 가져온 데이터 - 2026-12-30 업데이트, 글로벌 기준 / 진행 중인 주(12-28) 제외)
_DATES = ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14","2026-09-21","2026-09-28","2026-10-05","2026-10-12","2026-10-19","2026-10-26","2026-11-02","2026-11-09","2026-11-16","2026-11-23","2026-11-30","2026-12-07","2026-12-14","2026-12-21"]

# 앱 · PC 나누기 (2026-12-30부터): WAU · 지역별 WAU · NAU · 리텐션 시작 이벤트는 모두 앱만 — user platform is iOS, Android.
# PC 버전(www.biblessia.com, 2026-12-22 21시 공개)은 아래 PC_* 에 따로 — event surface is "pc".
# ⚠️ platform = Web에는 광고 도착지 biblessia.com/plan(surface "web", 12-28~)도 섞이므로 PC로 읽지 않는다.
WAU_DATA = {
    "dates": _DATES,
    "values": [2987,2945,3000,3047,2993,3146,3038,3040,3095,3100,3073,3087,3150,3584,3626,3629,3787,3964,3752,3662,3593,3694,3887,3957,4008,4446,4261,4248,4120,4427,4280,4417,4519,4691,4748,4596,4468,4532,4788,4670,4560,4543]
}

# WAU 지역별 분석 (한국 vs 한국 외) - 한국: country is South Korea / 한국 외: country is not South Korea
WAU_BY_REGION_DATA = {
    "dates": _DATES,
    "korea": [2926,2890,2928,2982,2928,3078,2981,2980,3000,2988,2964,2971,3036,3451,3493,3479,3640,3802,3587,3482,3421,3521,3708,3786,3865,4279,4087,4048,3908,4227,4085,4200,4316,4465,4500,4359,4232,4299,4552,4427,4324,4317],
    "non_korea": [76,87,96,89,88,93,84,91,121,138,131,144,134,154,154,195,197,204,214,223,219,233,231,221,193,191,212,242,253,249,240,256,252,266,283,276,275,269,280,285,289,270]
}

NAU_DATA = {
    "dates": _DATES,
    "values": [508,361,316,329,359,272,235,312,247,289,224,278,278,612,510,432,515,397,349,256,305,298,363,408,321,441,448,370,283,369,372,296,385,435,462,295,333,331,420,440,388,424]
}

# 리텐션: N-Day 방식(가입 시점 기준 7일 창, calendar 정렬 아님 — 이전 보고서와 동일), Last 16 Weeks / 글로벌.
# 각 코호트의 마지막 칸은 진행 중인 창이라 부분값. 마지막 두 대각선은 해석에서 제외.
RETENTION_DATA = [
    ["Segment", "Start Date", "Users", "Week 0", "Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6", "Week 7", "Week 8", "Week 9", "Week 10", "Week 11", "Week 12", "Week 13", "Week 14", "Week 15", "Week 16"],
    ["Global", "Overall", "Retained", 5752, 2648, 2243, 1870, 1528, 1336, 1143, 966, 778, 604, 494, 390, 285, 196, 105, 68, 24],
    ["Global", "Overall", "Retained %", "100.0%", "48.96%", "44.8%", "40.77%", "36.65%", "34.67%", "32.19%", "30.49%", "29.2%", "26.58%", "24.99%", "24.06%", "22.97%", "20.35%", "17.83%", "15.18%", "5.36%"],
    ["Global", "Dec 28, 2026", 215, 210],
    ["Global", "Dec 21, 2026", 424, 424, 31],
    ["Global", "Dec 14, 2026", 388, 388, 168, 43],
    ["Global", "Dec 07, 2026", 440, 440, 190, 157, 55],
    ["Global", "Nov 30, 2026", 420, 420, 203, 181, 152, 60],
    ["Global", "Nov 23, 2026", 331, 331, 179, 156, 144, 118, 27],
    ["Global", "Nov 16, 2026", 333, 333, 156, 147, 128, 110, 104, 30],
    ["Global", "Nov 09, 2026", 295, 295, 112, 99, 96, 89, 74, 68, 11],
    ["Global", "Nov 02, 2026", 462, 462, 220, 199, 182, 165, 156, 143, 132, 41],
    ["Global", "Oct 26, 2026", 435, 435, 203, 184, 159, 145, 141, 133, 125, 107, 20],
    ["Global", "Oct 19, 2026", 385, 385, 187, 170, 155, 133, 132, 126, 114, 113, 83, 23],
    ["Global", "Oct 12, 2026", 296, 296, 167, 133, 118, 109, 103, 101, 90, 83, 86, 65, 20],
    ["Global", "Oct 05, 2026", 372, 372, 191, 199, 170, 155, 138, 119, 111, 116, 94, 93, 84, 19],
    ["Global", "Sep 28, 2026", 369, 369, 228, 191, 180, 171, 161, 136, 124, 123, 107, 105, 94, 80, 32],
    ["Global", "Sep 21, 2026", 283, 283, 139, 123, 118, 118, 111, 101, 94, 82, 80, 69, 66, 58, 55, 16],
    ["Global", "Sep 14, 2026", 370, 370, 166, 160, 140, 132, 126, 119, 113, 106, 95, 95, 92, 83, 74, 61, 17],
    ["Global", "Sep 07, 2026", 448, 448, 228, 209, 192, 161, 146, 136, 132, 119, 110, 103, 101, 107, 91, 77, 68, 24],
]

# PC 버전 — 완료된 주. both = 앱 + PC 합계에서 겹치는 사람(앱 + PC - 전체)
PC_WEEKLY_DATA = {
    "dates": ["2026-12-21"],
    "active": [142],     # surface pc 전체(로그인 화면만 본 사람 포함)
    "both": [91],
    "home": [97],        # PageView - Home (로그인해서 홈까지 온 사람)
    "recorded": [64],    # Action - Complete Devotional
    "new": [53]
}
PC_DAILY_DATA = {
    "dates": ["2026-12-22","2026-12-23","2026-12-24","2026-12-25","2026-12-26","2026-12-27","2026-12-28","2026-12-29"],
    "values": [22,51,48,20,31,17,53,64]
}

# 후원 (Sponsorship) — Amplitude 결제 이벤트, 주간 (2026-12-30 업데이트 / 진행 중인 주(12-28) 제외)
# purchases  = "Action - Sponsorship Purchase" 이벤트 총수 (일시+정기 결제 완료)
# sub_starts = "Action - Subscription Start" 이벤트 총수 (정기후원 시작 — 정기 상품은 2026-08-01 개통)
SPONSORSHIP_WEEKLY_DATA = {
    "dates": _DATES[3:],
    "purchases": [36,55,21,19,15,13,9,9,5,3,14,13,8,13,18,15,7,10,6,21,8,16,13,22,24,21,21,7,9,9,20,23,18,12,11,18,15,9,13],
    "sub_starts": [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,1,4,4,7,2,8,9,8,7,0,4,1,6,8,9,4,5,7,6,1,6]
}

# 월별 총매출 (RevenueCat, KRW, gross revenue — 2026-12-30 업데이트)
# 4월은 런칭월 스파이크. 마지막 달은 부분 집계(해당 월 1일~어제).
SPONSORSHIP_REVENUE_DATA = {
    "months": ["2026-04","2026-05","2026-06","2026-07","2026-08","2026-09","2026-10","2026-11","2026-12"],
    "values": [2350000,544116,668699,647467,696820,1015166,1067205,1315489,1391826],
    "partial_last": "2026-12-01 ~ 2026-12-29"
}

# 후원 요약 (RevenueCat 대시보드 기준, 2026-12-30)
SPONSORSHIP_SUMMARY_DATA = [
    ["Active Subscriptions", 106],
    ["MRR (KRW)", 908914],
    ["Revenue Last 28d (KRW)", 1331826],
    ["As of", "2026-12-30"],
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

    # PC 시트 (앱과 나눔)
    ws_pc = wb.create_sheet("PC Weekly")
    for r in [["PC Weekly"], [], ["Date", "Active", "Both", "Home", "Recorded", "New"]] + [list(x) for x in zip(*PC_WEEKLY_DATA.values())]:
        ws_pc.append(r)
    ws_pcd = wb.create_sheet("PC Daily")
    create_timeseries_sheet(ws_pcd, "PC Daily Active Users", PC_DAILY_DATA)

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
    ws.cell(row=7, column=2, value=RETENTION_DATA[2][4]).border = BORDER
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
