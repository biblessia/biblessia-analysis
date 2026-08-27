#!/usr/bin/env python3
"""Amplitude 데이터를 Excel로 내보내기"""

import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

# 내보내기 폴더 설정
EXPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports")

# 데이터 정의 (Amplitude에서 가져온 데이터 - 2026-08-27 업데이트, 글로벌 기준 / 마지막 미완성주(08-24) 제외)
WAU_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17"],
    "values": [2984,2945,2998,3046,2992,3145,3036,3035,3091,3101,3065,3086,3144,3579,3618,3623,3779,3947,3740,3649,3576,3677,3858,3918]
}

# WAU 지역별 분석 (한국 vs 한국 외) - 한국: country is South Korea / 한국 외: country is not South Korea
WAU_BY_REGION_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17"],
    "korea": [2923,2890,2926,2981,2927,3077,2979,2975,2996,2989,2956,2970,3030,3446,3485,3473,3633,3785,3575,3469,3405,3504,3680,3749],
    "non_korea": [76,86,96,89,88,93,84,91,121,138,131,144,134,154,154,195,196,204,214,222,218,233,230,218]
}

NAU_DATA = {
    "dates": ["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17"],
    "values": [508,361,316,329,359,272,236,313,248,289,224,279,278,612,511,433,515,397,349,255,304,299,362,410]
}

# 리텐션: N-Day 방식, Last 16 Weeks / 글로벌. 최신 미완성 코호트(Aug 24)는 extract 단계에서 자동 제외됨.
RETENTION_DATA = [
    ["Segment", "Start Date", "Users", "Week 0", "Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Week 6", "Week 7", "Week 8", "Week 9", "Week 10", "Week 11", "Week 12", "Week 13", "Week 14", "Week 15", "Week 16"],
    ["Global", "Overall", "Retained", 5572, 2620, 2133, 1876, 1574, 1386, 1168, 946, 791, 594, 379, 312, 225, 152, 81, 55, 16],
    ["Global", "Overall", "Retained %", "100.0%", "50.88%", "43.97%", "41.1%", "36.72%", "34.75%", "32.29%", "30.44%", "30.21%", "27.12%", "25.25%", "26.24%", "25.28%", "22.13%", "20.1%", "22.18%", "6.45%"],
    ["Global", "Aug 24, 2026", 152, 152],
    ["Global", "Aug 17, 2026", 410, 410, 69],
    ["Global", "Aug 10, 2026", 362, 362, 144, 50],
    ["Global", "Aug 03, 2026", 299, 299, 133, 111, 42],
    ["Global", "Jul 27, 2026", 304, 304, 138, 133, 115, 39],
    ["Global", "Jul 20, 2026", 255, 255, 124, 101, 97, 86, 37],
    ["Global", "Jul 13, 2026", 349, 349, 181, 143, 118, 106, 101, 45],
    ["Global", "Jul 06, 2026", 397, 397, 221, 180, 172, 157, 145, 130, 49],
    ["Global", "Jun 29, 2026", 515, 515, 264, 214, 197, 180, 178, 166, 144, 48],
    ["Global", "Jun 22, 2026", 433, 433, 237, 187, 183, 155, 153, 145, 133, 112, 34],
    ["Global", "Jun 15, 2026", 511, 511, 266, 242, 237, 206, 189, 184, 177, 170, 163, 57],
    ["Global", "Jun 08, 2026", 612, 612, 271, 275, 246, 213, 182, 174, 166, 168, 149, 134, 20],
    ["Global", "Jun 01, 2026", 278, 278, 159, 127, 123, 114, 110, 93, 77, 88, 81, 79, 74, 33],
    ["Global", "May 25, 2026", 279, 279, 161, 133, 121, 108, 95, 89, 84, 79, 78, 69, 73, 69, 25],
    ["Global", "May 18, 2026", 224, 224, 128, 106, 103, 94, 89, 76, 76, 76, 68, 68, 73, 67, 58, 26],
    ["Global", "May 11, 2026", 289, 289, 138, 129, 122, 102, 98, 91, 79, 79, 76, 65, 60, 60, 58, 50, 23],
    ["Global", "May 04, 2026", 248, 248, 125, 108, 94, 80, 85, 81, 80, 81, 64, 58, 64, 65, 57, 50, 55, 16],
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
    ws.cell(row=7, column=2, value="50.88%").border = BORDER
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
