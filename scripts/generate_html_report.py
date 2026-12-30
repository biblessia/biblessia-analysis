#!/usr/bin/env python3
"""Excel 데이터를 읽어 HTML 리포트 생성"""

import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from openpyxl import load_workbook

# 프로젝트 루트 경로
PROJECT_ROOT = Path(__file__).parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"


def get_week_title():
    """현재 월 기준으로 'X월 보고서' 타이틀 생성"""
    month = datetime.now().month
    return f"{month}월 보고서"


def find_latest_excel():
    """최신 Excel 파일 찾기"""
    excel_files = sorted(REPORTS_DIR.glob("amplitude_report_*.xlsx"), reverse=True)
    if not excel_files:
        raise FileNotFoundError("No Excel files found in reports/")
    return excel_files[0]


def extract_timeseries(ws, start_row=4, exclude_last=True):
    """시계열 데이터 추출 (WAU, NAU)

    Args:
        exclude_last: True면 마지막 데이터 제외 (이번 주는 수집 중이므로)
    """
    data = {"dates": [], "values": []}
    for row in ws.iter_rows(min_row=start_row, values_only=True):
        if row[0] and row[1] is not None:
            data["dates"].append(str(row[0]))
            data["values"].append(row[1])

    # 이번 주 데이터 제외 (수집 중)
    if exclude_last and data["dates"]:
        data["excluded_date"] = data["dates"].pop()
        data["excluded_value"] = data["values"].pop()

    return data


def extract_retention(ws, exclude_last=True):
    """리텐션 데이터 추출

    Args:
        exclude_last: True면 최신 코호트 제외 (이번 주는 수집 중이므로)
    """
    data = {"headers": [], "rows": [], "excluded_cohort": None}
    for idx, row in enumerate(ws.iter_rows(min_row=3, values_only=True)):
        if row[0]:
            row_data = [cell if cell is not None else "" for cell in row]
            if idx == 0:
                data["headers"] = row_data
            else:
                data["rows"].append(row_data)

    # 이번 주 코호트 제외 (Overall 행 제외하고 첫 번째 코호트가 최신)
    if exclude_last and len(data["rows"]) > 2:
        # Overall Retained, Overall Retained % 다음이 최신 코호트
        for i, row in enumerate(data["rows"]):
            if "Overall" not in str(row[1]):
                data["excluded_cohort"] = data["rows"].pop(i)
                break

    return data


def extract_wau_by_region(ws):
    """WAU 지역별 데이터 추출 (한국 vs 한국 외)"""
    data = {"dates": [], "korea": [], "non_korea": []}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row[0] and row[1] is not None and row[2] is not None:
            data["dates"].append(str(row[0]))
            data["korea"].append(row[1])
            data["non_korea"].append(row[2])
    return data


def extract_sponsorship_weekly(ws):
    """후원 주간 결제 데이터 추출 (Date, Purchases, Sub Starts)"""
    data = {"dates": [], "purchases": [], "sub_starts": []}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row[0] and row[1] is not None and row[2] is not None:
            data["dates"].append(str(row[0]))
            data["purchases"].append(row[1])
            data["sub_starts"].append(row[2])
    return data


def extract_sponsorship_revenue(ws):
    """월별 매출 데이터 추출 (Month, Revenue) + 부분 집계 노트"""
    data = {"months": [], "values": [], "partial_note": ""}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row[0] and row[1] is not None and isinstance(row[1], (int, float)):
            data["months"].append(str(row[0]))
            data["values"].append(row[1])
        elif row[0] and str(row[0]).startswith("Partial"):
            data["partial_note"] = str(row[0])
    return data


def extract_sponsorship_summary(ws):
    """후원 요약 추출 (Metric, Value 키-값)"""
    data = {}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row[0] is not None and row[1] is not None:
            data[str(row[0])] = row[1]
    return data


def extract_all_data(excel_path):
    """모든 시트에서 데이터 추출"""
    wb = load_workbook(excel_path, data_only=True)

    data = {
        "file": excel_path.name,
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "wau": None,
        "wau_by_region": None,
        "nau": None,
        "retention": None,
        "sponsorship_weekly": None,
        "sponsorship_revenue": None,
        "sponsorship_summary": None
    }

    if "WAU" in wb.sheetnames:
        data["wau"] = extract_timeseries(wb["WAU"], exclude_last=False)

    if "WAU by Region" in wb.sheetnames:
        data["wau_by_region"] = extract_wau_by_region(wb["WAU by Region"])

    if "PC Weekly" in wb.sheetnames:
        data["pc_weekly"] = [list(r) for r in wb["PC Weekly"].iter_rows(min_row=4, values_only=True) if r[0]]
        data["pc_daily"] = extract_timeseries(wb["PC Daily"], exclude_last=False)

    if "NAU" in wb.sheetnames:
        data["nau"] = extract_timeseries(wb["NAU"], exclude_last=False)

    if "Weekly Retention" in wb.sheetnames:
        data["retention"] = extract_retention(wb["Weekly Retention"], exclude_last=False)

    if "Sponsorship Weekly" in wb.sheetnames:
        data["sponsorship_weekly"] = extract_sponsorship_weekly(wb["Sponsorship Weekly"])

    if "Sponsorship Revenue" in wb.sheetnames:
        data["sponsorship_revenue"] = extract_sponsorship_revenue(wb["Sponsorship Revenue"])

    if "Sponsorship Summary" in wb.sheetnames:
        data["sponsorship_summary"] = extract_sponsorship_summary(wb["Sponsorship Summary"])

    return data


def generate_html(data, insights=None, title=None):
    """HTML 리포트 생성 (Dark Theme)

    Args:
        data: 추출된 데이터
        insights: 인사이트 딕셔너리 (없으면 placeholder)
        title: 보고서 타이틀 (없으면 자동 생성)
    """
    # 타이틀 자동 생성
    if title is None:
        title = get_week_title()

    # 기본 인사이트 (placeholder)
    if insights is None:
        insights = {
            "summary": "<!-- SUMMARY_INSIGHT -->",
            "wau": "<!-- WAU_INSIGHT -->",
            "wau_region": "<!-- WAU_REGION_INSIGHT -->",
            "nau": "<!-- NAU_INSIGHT -->",
            "retention": "<!-- RETENTION_INSIGHT -->",
            "retention_over_time": "<!-- RETENTION_OVER_TIME_INSIGHT -->",
            "sponsorship": "<!-- SPONSORSHIP_INSIGHT -->"
        }
    # 하위 호환: 키 누락 시 placeholder
    insights.setdefault("wau_region", "<!-- WAU_REGION_INSIGHT -->")
    insights.setdefault("sponsorship", "<!-- SPONSORSHIP_INSIGHT -->")

    # WAU/NAU 차트 데이터 - 날짜 포맷 간소화
    wau_labels_short = []
    nau_labels_short = []
    if data["wau"]:
        for d in data["wau"]["dates"]:
            # "2025-07-28" -> "Jul 28"
            try:
                dt = datetime.strptime(d, "%Y-%m-%d")
                wau_labels_short.append(dt.strftime("%b %d"))
            except:
                wau_labels_short.append(d)
    if data["nau"]:
        for d in data["nau"]["dates"]:
            try:
                dt = datetime.strptime(d, "%Y-%m-%d")
                nau_labels_short.append(dt.strftime("%b %d"))
            except:
                nau_labels_short.append(d)

    wau_labels = json.dumps(wau_labels_short) if data["wau"] else "[]"
    wau_values = json.dumps(data["wau"]["values"]) if data["wau"] else "[]"
    nau_labels = json.dumps(nau_labels_short) if data["nau"] else "[]"
    nau_values = json.dumps(data["nau"]["values"]) if data["nau"] else "[]"

    # WAU 지역별 차트 데이터
    region_labels_short = []
    region_korea = []
    region_non_korea = []
    region_non_korea_share = []
    if data.get("wau_by_region"):
        for d in data["wau_by_region"]["dates"]:
            try:
                dt = datetime.strptime(d, "%Y-%m-%d")
                region_labels_short.append(dt.strftime("%b %d"))
            except Exception:
                region_labels_short.append(d)
        region_korea = data["wau_by_region"]["korea"]
        region_non_korea = data["wau_by_region"]["non_korea"]
        for k, nk in zip(region_korea, region_non_korea):
            total = (k or 0) + (nk or 0)
            region_non_korea_share.append(round((nk / total * 100), 2) if total else 0)

    region_labels = json.dumps(region_labels_short)
    region_korea_json = json.dumps(region_korea)
    region_non_korea_json = json.dumps(region_non_korea)
    region_non_korea_share_json = json.dumps(region_non_korea_share)

    # 최신/이전 지역별 통계
    if region_korea and region_non_korea:
        latest_korea = region_korea[-1]
        latest_non_korea = region_non_korea[-1]
        prev_korea = region_korea[-2] if len(region_korea) >= 2 else latest_korea
        prev_non_korea = region_non_korea[-2] if len(region_non_korea) >= 2 else latest_non_korea
        latest_non_korea_share = region_non_korea_share[-1]
        non_korea_wow = ((latest_non_korea - prev_non_korea) / prev_non_korea * 100) if prev_non_korea else 0
        korea_wow = ((latest_korea - prev_korea) / prev_korea * 100) if prev_korea else 0
    else:
        latest_korea = latest_non_korea = prev_korea = prev_non_korea = 0
        latest_non_korea_share = non_korea_wow = korea_wow = 0

    # Summary 계산
    if data["wau"] and len(data["wau"]["values"]) >= 2:
        latest_wau = data["wau"]["values"][-1]
        prev_wau = data["wau"]["values"][-2]
        wau_change = ((latest_wau - prev_wau) / prev_wau * 100) if prev_wau else 0
    else:
        latest_wau = prev_wau = wau_change = 0

    if data["nau"] and len(data["nau"]["values"]) >= 2:
        latest_nau = data["nau"]["values"][-1]
        prev_nau = data["nau"]["values"][-2]
        nau_change = ((latest_nau - prev_nau) / prev_nau * 100) if prev_nau else 0
    else:
        latest_nau = prev_nau = nau_change = 0

    # Retention Week 1 및 곡선 데이터
    week1_retention = "-"
    week1_retention_val = 0  # 평균 리텐션 값 (비교용)
    latest_cohort_retention = "-"
    latest_cohort_retention_val = 0  # 최근 코호트 리텐션 값 (비교용)
    latest_cohort_diff = 0  # 평균 대비 차이 (pp)
    retention_curve_labels = []
    retention_curve_values = []
    if data["retention"] and len(data["retention"]["rows"]) >= 2:
        # "Overall" "Retained %" 행 찾기
        for row in data["retention"]["rows"]:
            if "Overall" in str(row[1]) and "%" in str(row[2]):
                # 소수점 반올림하여 정수로 표시
                if len(row) > 4 and row[4]:
                    week1_retention_val = float(str(row[4]).replace("%", ""))
                    week1_retention = f"{round(week1_retention_val)}%"
                else:
                    week1_retention = "-"
                # 리텐션 곡선 데이터 추출 (W12까지만 — 월간 건강검진 범위.
                # W13+ 는 16주 윈도우에서 항상 코호트 2~3개짜리 저신뢰 구간이라 월간 곡선에서 제외.
                # 장기 안착점(asymptote) 판단은 코호트별 곡선/분기 회고에서 다룬다)
                for i, val in enumerate(row[3:]):
                    if i > 12:  # W12까지만 (W0 ~ W12 = 13개)
                        break
                    if val and "%" in str(val):
                        retention_curve_labels.append(f"W{i}")
                        # % 제거하고 숫자로 변환
                        retention_curve_values.append(float(str(val).replace("%", "")))
                break

    # 주차별 관측 코호트 수 계산 — Overall 곡선의 꼬리는 오래된 소수 코호트만으로 계산되므로
    # 코호트 수가 적은 구간(<3)은 차트에서 저신뢰(점선) 구간으로 구분 표시한다 (구성 편향 착시 방지)
    retention_curve_coverage = []
    if data["retention"] and retention_curve_values:
        cohort_rows = [
            row for row in data["retention"]["rows"]
            if "Overall" not in str(row[1]) and "Start Date" not in str(row[1])
            and len(row) > 3 and isinstance(row[3], (int, float))
        ]
        for i in range(len(retention_curve_values)):
            col_idx = 3 + i
            count = sum(
                1 for row in cohort_rows
                if len(row) > col_idx and row[col_idx] not in (None, "")
                and isinstance(row[col_idx], (int, float))
            )
            retention_curve_coverage.append(count)

        # 최근 코호트 중 Week 1 데이터가 valid한 것 찾기
        # 가장 최신 코호트의 Week 1은 아직 수집 중이므로 두 번째 코호트를 사용
        valid_week1_cohorts = []
        for row in data["retention"]["rows"]:
            if "Overall" not in str(row[1]) and len(row) > 4 and row[4] and row[4] != "":
                # Week 0 (row[3])과 Week 1 (row[4])이 있는 경우
                if row[3] and row[4] and isinstance(row[3], (int, float)) and isinstance(row[4], (int, float)):
                    valid_week1_cohorts.append(row)

        # 세 번째 코호트 사용 (N-Day 7일 창이라 최근 두 코호트의 Week 1은 아직 열려 있음)
        if len(valid_week1_cohorts) >= 3:
            row = valid_week1_cohorts[2]
            latest_cohort_retention_val = round(row[4] / row[3] * 100)
            latest_cohort_retention = f"{latest_cohort_retention_val}%"
            latest_cohort_diff = latest_cohort_retention_val - round(week1_retention_val)

    # Week 1~4 리텐션 추이 데이터 추출 (코호트별)
    # 각 Week별로 valid 데이터가 있는 코호트들의 리텐션 추이
    week_trends = {1: [], 2: [], 3: [], 4: []}
    if data["retention"] and len(data["retention"]["rows"]) >= 2:
        for row in data["retention"]["rows"]:
            # Overall 행 제외
            if "Overall" in str(row[1]):
                continue
            # 최신 코호트 제외 (Week 1 데이터가 없으면 제외)
            if len(row) <= 4 or not row[4]:
                continue

            date = str(row[1]).replace(", 2025", "").replace(", 2026", "")  # "Dec 29, 2025" -> "Dec 29"
            week0 = row[3]  # Week 0 사용자 수

            if not week0 or not isinstance(week0, (int, float)) or week0 == 0:
                continue

            # Week 1~4 리텐션 계산
            for week_num in [1, 2, 3, 4]:
                col_idx = 3 + week_num  # Week 1=4, Week 2=5, Week 3=6, Week 4=7
                if len(row) > col_idx and row[col_idx] and isinstance(row[col_idx], (int, float)):
                    retention_pct = round(row[col_idx] / week0 * 100, 1)
                    week_trends[week_num].append({"date": date, "retention": retention_pct})

    # 각 Week 추이를 오래된 순서로 정렬 (차트 X축)
    # 최신 두 데이터 포인트는 7일 창이 아직 열려 있으므로 제외
    for week_num in week_trends:
        week_trends[week_num] = list(reversed(week_trends[week_num]))
        if len(week_trends[week_num]) > 0:
            week_trends[week_num] = week_trends[week_num][:-2]  # 최신 두 개 제외

    # WAU 테이블 행
    wau_table_rows = ""
    if data["wau"]:
        for date, value in zip(data["wau"]["dates"], data["wau"]["values"]):
            wau_table_rows += f"<tr><td>{date}</td><td>{value:,}</td></tr>\n"

    # NAU 테이블 행
    nau_table_rows = ""
    if data["nau"]:
        for date, value in zip(data["nau"]["dates"], data["nau"]["values"]):
            nau_table_rows += f"<tr><td>{date}</td><td>{value:,}</td></tr>\n"

    # Retention 테이블 (W14까지 = 18개 컬럼: Segment, Start Date, Users, W0~W14)
    MAX_RETENTION_COLS = 18  # W14까지
    retention_table = ""
    if data["retention"]:
        # 헤더
        retention_table += "<tr>"
        for h in data["retention"]["headers"][:MAX_RETENTION_COLS]:
            retention_table += f"<th>{h}</th>"
        retention_table += "</tr>\n"

        # 데이터 행
        for row in data["retention"]["rows"]:
            retention_table += "<tr>"
            for i, cell in enumerate(row[:MAX_RETENTION_COLS]):
                if i >= 3 and isinstance(cell, (int, float)):
                    retention_table += f"<td class='retention-cell'>{cell:,}</td>"
                else:
                    retention_table += f"<td>{cell}</td>"
            retention_table += "</tr>\n"

    # 후원 섹션 데이터
    sp_weekly = data.get("sponsorship_weekly")
    sp_revenue = data.get("sponsorship_revenue")
    sp_summary = data.get("sponsorship_summary") or {}

    sp_labels_short = []
    if sp_weekly:
        for d in sp_weekly["dates"]:
            try:
                dt = datetime.strptime(d, "%Y-%m-%d")
                sp_labels_short.append(dt.strftime("%b %d"))
            except Exception:
                sp_labels_short.append(d)
    sp_labels = json.dumps(sp_labels_short)
    sp_purchases = json.dumps(sp_weekly["purchases"]) if sp_weekly else "[]"
    sp_sub_starts = json.dumps(sp_weekly["sub_starts"]) if sp_weekly else "[]"

    rev_labels_short = []
    if sp_revenue:
        for m in sp_revenue["months"]:
            # "2026-04" -> "4월"
            try:
                rev_labels_short.append(f"{int(m.split('-')[1])}월")
            except Exception:
                rev_labels_short.append(m)
    rev_labels = json.dumps(rev_labels_short)
    rev_values = json.dumps(sp_revenue["values"]) if sp_revenue else "[]"
    rev_partial_note = sp_revenue["partial_note"].replace("Partial last month:", "마지막 달은 부분 집계:") if sp_revenue and sp_revenue.get("partial_note") else ""

    sp_mrr = sp_summary.get("MRR (KRW)", 0) or 0
    sp_active_subs = sp_summary.get("Active Subscriptions", 0) or 0
    sp_rev_28d = sp_summary.get("Revenue Last 28d (KRW)", 0) or 0

    if sp_weekly and len(sp_weekly["purchases"]) >= 2:
        sp_latest_purchases = sp_weekly["purchases"][-1]
        sp_prev_purchases = sp_weekly["purchases"][-2]
        sp_latest_sub_starts = sp_weekly["sub_starts"][-1]
    else:
        sp_latest_purchases = sp_prev_purchases = sp_latest_sub_starts = 0

    # 후원 원본 데이터 테이블
    sp_table_rows = ""
    if sp_weekly:
        for date, p, s in zip(sp_weekly["dates"], sp_weekly["purchases"], sp_weekly["sub_starts"]):
            sp_table_rows += f"<tr><td>{date}</td><td>{p:,}</td><td>{s:,}</td></tr>\n"
    rev_table_rows = ""
    if sp_revenue:
        for m, v in zip(sp_revenue["months"], sp_revenue["values"]):
            rev_table_rows += f"<tr><td>{m}</td><td>₩{round(v):,}</td></tr>\n"

    # 앱 · PC 섹션 (PC 시트가 있을 때만)
    pc_section = pc_script = ""
    app_label = ""
    if data.get("pc_weekly"):
        app_label = " (앱)"
        _, pc_active, pc_both, pc_home, pc_rec, pc_new = data["pc_weekly"][-1]
        pc_rows = ""
        wau_by_date = dict(zip(data["wau"]["dates"], data["wau"]["values"]))
        nau_by_date = dict(zip(data["nau"]["dates"], data["nau"]["values"]))
        for d, a, b, _h, _r, n in data["pc_weekly"]:
            pc_rows += f"<tr><td>{d}</td><td>{wau_by_date.get(d, 0):,}</td><td>{a:,}</td><td>{b:,}</td><td>{wau_by_date.get(d, 0) + a - b:,}</td><td>{nau_by_date.get(d, 0):,}</td><td>{n:,}</td></tr>\n"
        pc_section = f'''
        <!-- 앱 · PC 섹션 -->
        <div class="section">
            <h2>앱과 PC</h2>
            <div class="region-stats">
                <div class="region-stat-card">
                    <div class="region-label">앱 WAU</div>
                    <div class="region-value">{latest_wau:,}<span class="region-unit">명</span></div>
                    <div class="region-change">신규 {latest_nau:,}명</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">PC WAU</div>
                    <div class="region-value">{pc_active:,}<span class="region-unit">명</span></div>
                    <div class="region-change">그중 앱도 쓴 사람 {pc_both:,}명</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">PC에서 기록한 사람</div>
                    <div class="region-value">{pc_rec:,}<span class="region-unit">명</span></div>
                    <div class="region-change">홈까지 온 사람 {pc_home:,}명</div>
                </div>
            </div>
            <div class="chart-container">
                <canvas id="pcDailyChart"></canvas>
            </div>
            <p style="font-size: 0.8rem; color: var(--text-muted); margin: 12px 4px 0;">※ 막대는 PC 일별 접속자(로그인 화면만 본 사람 포함). 이 보고서의 WAU · 지역별 · NAU · 리텐션은 모두 앱 기준입니다.</p>
            <div class="insight-box">
                <h3>앱과 PC 분석</h3>
                <div id="pc-insight"><!-- PC_INSIGHT --></div>
            </div>
            <button class="collapsible" onclick="toggleCollapsible(this)">원본 데이터 보기</button>
            <div class="collapsible-content">
                <div class="data-table">
                    <table>
                        <thead><tr><th>주 시작일</th><th>앱 WAU</th><th>PC WAU</th><th>둘 다</th><th>합계(겹침 제외)</th><th>앱 신규</th><th>PC 신규</th></tr></thead>
                        <tbody>{pc_rows}</tbody>
                    </table>
                </div>
            </div>
        </div>
'''
        pc_labels = json.dumps([datetime.strptime(d, "%Y-%m-%d").strftime("%b %d") for d in data["pc_daily"]["dates"]])
        pc_script = f'''
        // PC 일별 접속자
        new Chart(document.getElementById('pcDailyChart'), {{
            type: 'bar',
            data: {{
                labels: {pc_labels},
                datasets: [{{ label: 'PC 접속자', data: {json.dumps(data["pc_daily"]["values"])}, backgroundColor: '#00d4aa', borderRadius: 4, maxBarThickness: 40 }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{
                    x: {{ grid: {{ display: false }} }},
                    y: {{ beginAtZero: true, grid: {{ color: '#1a1a1a' }} }}
                }}
            }}
        }});
'''

    # 날짜 포맷팅
    # 날짜를 한국어 형식으로 변환 (2026-01-13 -> 2026년 1월 13일 작성)
    date_str = data["generated"].split()[0]
    date_parts = date_str.split("-")
    report_date = f"{date_parts[0]}년 {int(date_parts[1])}월 {int(date_parts[2])}일 작성"

    html = f'''<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - {report_date}</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --bg-primary: #0a0a0a;
            --bg-secondary: #111111;
            --bg-tertiary: #1a1a1a;
            --bg-card: #141414;
            --border-subtle: #222222;
            --border-light: #333333;
            --text-primary: #ffffff;
            --text-secondary: #a0a0a0;
            --text-muted: #666666;
            --accent-primary: #00d4aa;
            --accent-secondary: #00b894;
            --accent-glow: rgba(0, 212, 170, 0.15);
            --positive: #00d4aa;
            --negative: #ff6b6b;
            --chart-wau: #ffffff;
            --chart-nau: #00d4aa;
            --chart-retention: #a0a0a0;
            --chart-cohort: #00d4aa;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        html {{
            scroll-behavior: smooth;
        }}

        body {{
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.7;
            font-weight: 400;
            letter-spacing: -0.01em;
        }}

        /* Subtle noise texture overlay */
        body::before {{
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E");
            opacity: 0.03;
            pointer-events: none;
            z-index: 1000;
        }}

        .container {{
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 24px;
            position: relative;
        }}

        /* Header */
        header {{
            text-align: center;
            padding: 80px 40px;
            margin-bottom: 60px;
            position: relative;
            border-bottom: 1px solid var(--border-subtle);
        }}

        header::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 50%;
            transform: translateX(-50%);
            width: 1px;
            height: 40px;
            background: linear-gradient(to bottom, transparent, var(--accent-primary));
        }}

        .report-label {{
            font-size: 0.75rem;
            font-weight: 500;
            letter-spacing: 0.2em;
            text-transform: uppercase;
            color: var(--accent-primary);
            margin-bottom: 24px;
            display: inline-block;
        }}

        header h1 {{
            font-size: 3rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            margin-bottom: 16px;
            background: linear-gradient(135deg, var(--text-primary) 0%, var(--text-secondary) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }}

        header .meta {{
            font-size: 0.875rem;
            color: var(--text-muted);
            font-weight: 400;
        }}

        header .meta span {{
            margin: 0 12px;
            opacity: 0.5;
        }}

        /* Sections */
        .section {{
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: 16px;
            padding: 40px;
            margin-bottom: 32px;
            position: relative;
            overflow: hidden;
        }}

        .section::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 1px;
            background: linear-gradient(90deg, transparent, var(--border-light), transparent);
        }}

        .section h2 {{
            font-size: 1.5rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            color: var(--text-primary);
            margin-bottom: 32px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border-subtle);
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        .section h2::before {{
            content: '';
            width: 4px;
            height: 20px;
            background: var(--accent-primary);
            border-radius: 2px;
        }}

        /* Summary Grid */
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 24px;
            margin-bottom: 40px;
        }}

        @media (max-width: 768px) {{
            .summary-grid {{
                grid-template-columns: 1fr;
            }}
        }}

        .metric-card {{
            background: var(--bg-tertiary);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 28px;
            text-align: center;
            position: relative;
            transition: all 0.3s ease;
        }}

        .metric-card:hover {{
            border-color: var(--border-light);
            transform: translateY(-2px);
        }}

        .metric-card .value {{
            font-size: 2.75rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            color: var(--text-primary);
            line-height: 1.2;
            margin-bottom: 8px;
        }}

        .metric-card .label {{
            font-size: 0.8rem;
            font-weight: 500;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 12px;
        }}

        .metric-card .change {{
            font-size: 0.875rem;
            font-weight: 500;
            padding: 4px 12px;
            border-radius: 20px;
            display: inline-block;
        }}

        .change.positive {{
            color: var(--positive);
            background: rgba(0, 212, 170, 0.1);
        }}

        .change.negative {{
            color: var(--negative);
            background: rgba(255, 107, 107, 0.1);
        }}

        .change.neutral {{
            color: var(--text-secondary);
            background: var(--bg-secondary);
        }}

        /* Insight Box */
        .insight-box {{
            background: var(--bg-tertiary);
            border: 1px solid var(--accent-primary);
            border-radius: 12px;
            padding: 28px;
            margin: 32px 0;
            position: relative;
            box-shadow: 0 0 40px var(--accent-glow);
        }}

        .insight-box::before {{
            content: '';
            position: absolute;
            top: -1px;
            left: 20%;
            right: 20%;
            height: 1px;
            background: linear-gradient(90deg, transparent, var(--accent-primary), transparent);
        }}

        .insight-box h3 {{
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.15em;
            text-transform: uppercase;
            color: var(--accent-primary);
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .insight-box h3::before {{
            content: '';
            width: 8px;
            height: 8px;
            background: var(--accent-primary);
            border-radius: 50%;
            box-shadow: 0 0 12px var(--accent-primary);
        }}

        .insight-box p {{
            color: var(--text-secondary);
            font-size: 0.95rem;
            line-height: 1.8;
        }}

        .insight-box strong {{
            color: var(--text-primary);
            font-weight: 600;
        }}

        .insight-box ul {{
            margin: 12px 0 12px 20px;
            color: var(--text-secondary);
        }}

        .insight-box li {{
            margin-bottom: 8px;
            line-height: 1.7;
        }}

        .insight-box li strong {{
            color: var(--accent-primary);
        }}

        /* Chart Container */
        .chart-container {{
            position: relative;
            height: 380px;
            margin: 24px 0;
            padding: 20px;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
        }}

        /* Region Stats (Korea vs Non-Korea) */
        .region-stats {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 16px;
        }}

        @media (max-width: 768px) {{
            .region-stats {{
                grid-template-columns: 1fr;
            }}
        }}

        .region-stat-card {{
            background: var(--bg-tertiary);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 24px;
            text-align: center;
        }}

        .region-stat-card .region-label {{
            font-size: 0.75rem;
            font-weight: 500;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 12px;
        }}

        .region-stat-card .region-value {{
            font-size: 2.25rem;
            font-weight: 700;
            color: var(--text-primary);
            line-height: 1.2;
            letter-spacing: -0.03em;
        }}

        .region-stat-card .region-unit {{
            font-size: 1rem;
            font-weight: 500;
            color: var(--text-secondary);
            margin-left: 4px;
        }}

        .region-stat-card .region-change {{
            margin-top: 10px;
            font-size: 0.8rem;
            color: var(--text-muted);
        }}

        .region-stat-card .region-change.positive {{ color: var(--positive); }}
        .region-stat-card .region-change.negative {{ color: var(--negative); }}

        /* Tables */
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.875rem;
        }}

        th, td {{
            padding: 14px 12px;
            text-align: left;
            border-bottom: 1px solid var(--border-subtle);
        }}

        th {{
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: var(--text-muted);
            background: var(--bg-secondary);
        }}

        td {{
            color: var(--text-secondary);
            font-variant-numeric: tabular-nums;
        }}

        tr:hover td {{
            background: var(--bg-tertiary);
            color: var(--text-primary);
        }}

        .retention-cell {{
            text-align: center;
            font-weight: 500;
        }}

        .data-table {{
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
        }}

        .data-table::-webkit-scrollbar {{
            width: 6px;
        }}

        .data-table::-webkit-scrollbar-track {{
            background: var(--bg-secondary);
        }}

        .data-table::-webkit-scrollbar-thumb {{
            background: var(--border-light);
            border-radius: 3px;
        }}

        /* Collapsible */
        .collapsible {{
            cursor: pointer;
            padding: 14px 20px;
            background: var(--bg-tertiary);
            border: 1px solid var(--border-subtle);
            border-radius: 8px;
            width: 100%;
            text-align: left;
            font-family: 'Pretendard', sans-serif;
            font-size: 0.875rem;
            font-weight: 500;
            color: var(--text-secondary);
            margin-top: 24px;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .collapsible::before {{
            content: '+';
            font-size: 1.1rem;
            color: var(--accent-primary);
            font-weight: 300;
            transition: transform 0.2s ease;
        }}

        .collapsible:hover {{
            background: var(--bg-secondary);
            border-color: var(--border-light);
            color: var(--text-primary);
        }}

        .collapsible-content {{
            display: none;
            padding-top: 20px;
            animation: fadeIn 0.3s ease;
        }}

        .collapsible-content.active {{
            display: block;
        }}

        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(-10px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        /* Footer */
        footer {{
            text-align: center;
            padding: 60px 40px;
            border-top: 1px solid var(--border-subtle);
            margin-top: 40px;
        }}

        footer p {{
            font-size: 0.8rem;
            color: var(--text-muted);
            letter-spacing: 0.02em;
        }}

        footer .logo {{
            font-weight: 700;
            color: var(--accent-primary);
        }}

        /* Animations */
        .section {{
            animation: slideUp 0.6s ease forwards;
            opacity: 0;
        }}

        .section:nth-child(1) {{ animation-delay: 0.1s; }}
        .section:nth-child(2) {{ animation-delay: 0.2s; }}
        .section:nth-child(3) {{ animation-delay: 0.3s; }}
        .section:nth-child(4) {{ animation-delay: 0.4s; }}
        .section:nth-child(5) {{ animation-delay: 0.5s; }}

        @keyframes slideUp {{
            from {{
                opacity: 0;
                transform: translateY(30px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="report-label">비블레시아 월간 보고서</div>
            <h1>{title}</h1>
            <p class="meta">{report_date}</p>
        </header>

        <!-- 핵심 요약 -->
        <div class="section">
            <h2>핵심 요약</h2>
            <div class="summary-grid">
                <div class="metric-card">
                    <div class="value">{latest_wau:,}명</div>
                    <div class="label">최신 WAU{app_label}</div>
                    <div class="change {"positive" if wau_change >= 0 else "negative"}">전주 대비 {wau_change:+.1f}%</div>
                </div>
                <div class="metric-card">
                    <div class="value">{latest_nau:,}명</div>
                    <div class="label">최신 NAU{app_label}</div>
                    <div class="change {"positive" if nau_change >= 0 else "negative"}">전주 대비 {nau_change:+.1f}%</div>
                </div>
                <div class="metric-card">
                    <div class="value">{week1_retention}</div>
                    <div class="label">1주차 리텐션 평균</div>
                    <div class="change neutral">16주 평균</div>
                </div>
                <div class="metric-card">
                    <div class="value">{latest_cohort_retention}</div>
                    <div class="label">최근 1주차 리텐션</div>
                    <div class="change {"positive" if latest_cohort_diff >= 0 else "negative"}">평균 대비 {latest_cohort_diff:+d}%p</div>
                </div>
            </div>
            <div class="insight-box">
                <h3>핵심 인사이트</h3>
                <div id="summary-insight">{insights["summary"]}</div>
            </div>
        </div>

        <!-- WAU 섹션 -->
        <div class="section">
            <h2>WAU (주간 활성 사용자)</h2>
            <div class="chart-container">
                <canvas id="wauChart"></canvas>
            </div>
            <div class="insight-box">
                <h3>WAU 분석</h3>
                <div id="wau-insight">{insights["wau"]}</div>
            </div>
            <button class="collapsible" onclick="toggleCollapsible(this)">원본 데이터 보기</button>
            <div class="collapsible-content">
                <div class="data-table">
                    <table>
                        <thead><tr><th>날짜</th><th>값</th></tr></thead>
                        <tbody>{wau_table_rows}</tbody>
                    </table>
                </div>
            </div>
        </div>

{pc_section}
        <!-- WAU 지역별 분석 섹션 (글로벌 오픈 후) -->
        <div class="section">
            <h2>WAU 지역별 분석 (한국 vs 한국 외)</h2>
            <div class="region-stats">
                <div class="region-stat-card">
                    <div class="region-label">한국</div>
                    <div class="region-value">{latest_korea:,}<span class="region-unit">명</span></div>
                    <div class="region-change {"positive" if korea_wow >= 0 else "negative"}">전주 대비 {korea_wow:+.1f}%</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">한국 외 (글로벌)</div>
                    <div class="region-value">{latest_non_korea:,}<span class="region-unit">명</span></div>
                    <div class="region-change {"positive" if non_korea_wow >= 0 else "negative"}">전주 대비 {non_korea_wow:+.1f}%</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">한국 외 비중</div>
                    <div class="region-value">{latest_non_korea_share:.2f}<span class="region-unit">%</span></div>
                    <div class="region-change">전체 WAU 중 한국 외 사용자</div>
                </div>
            </div>
            <div class="chart-container">
                <canvas id="wauRegionChart"></canvas>
            </div>
            <div class="chart-container" style="margin-top: 24px;">
                <canvas id="wauRegionShareChart"></canvas>
            </div>
            <div class="insight-box">
                <h3>지역별 WAU 분석</h3>
                <div id="wau-region-insight">{insights["wau_region"]}</div>
            </div>
        </div>

        <!-- NAU 섹션 -->
        <div class="section">
            <h2>NAU (주간 신규 사용자)</h2>
            <div class="chart-container">
                <canvas id="nauChart"></canvas>
            </div>
            <div class="insight-box">
                <h3>NAU 분석</h3>
                <div id="nau-insight">{insights["nau"]}</div>
            </div>
            <button class="collapsible" onclick="toggleCollapsible(this)">원본 데이터 보기</button>
            <div class="collapsible-content">
                <div class="data-table">
                    <table>
                        <thead><tr><th>날짜</th><th>값</th></tr></thead>
                        <tbody>{nau_table_rows}</tbody>
                    </table>
                </div>
            </div>
        </div>

        <!-- 주간 리텐션 섹션 -->
        <div class="section">
            <h2>주간 리텐션</h2>
            <div class="chart-container">
                <canvas id="retentionCurveChart"></canvas>
            </div>
            <p style="font-size: 12.5px; color: #6b6b6b; margin: 10px 4px 0;">
                ※ 곡선은 월간 건강검진 범위인 W12(3개월)까지 표시합니다. 그 이후는 관측 코호트가 적어
                특정 코호트의 개성이 곡선을 좌우하는 저신뢰 구간이라 제외하며(코호트 3개 미만 구간은 점선),
                장기 안착점 판단은 코호트별 곡선과 분기 회고에서 다룹니다.
            </p>
            <div class="insight-box">
                <h3>리텐션 분석</h3>
                <div id="retention-insight">{insights["retention"]}</div>
            </div>
            <button class="collapsible" onclick="toggleCollapsible(this)">원본 데이터 보기</button>
            <div class="collapsible-content">
                <div class="data-table">
                    <table>
                        {retention_table}
                    </table>
                </div>
            </div>
        </div>

        <!-- 코호트별 리텐션 추이 섹션 -->
        <div class="section">
            <h2>코호트별 리텐션 추이</h2>
            <div class="chart-container">
                <canvas id="retentionChart"></canvas>
            </div>
            <div class="insight-box">
                <h3>리텐션 트렌드 분석</h3>
                <div id="retention-over-time-insight">{insights["retention_over_time"]}</div>
            </div>
        </div>

        <!-- 후원 섹션 -->
        <div class="section">
            <h2>후원 (Sponsorship)</h2>
            <div class="region-stats">
                <div class="region-stat-card">
                    <div class="region-label">MRR (정기후원)</div>
                    <div class="region-value">₩{sp_mrr:,.0f}</div>
                    <div class="region-change">활성 정기후원 {sp_active_subs}건</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">최근 28일 매출</div>
                    <div class="region-value">₩{sp_rev_28d:,.0f}</div>
                    <div class="region-change">RevenueCat 기준 (gross)</div>
                </div>
                <div class="region-stat-card">
                    <div class="region-label">최신 주 결제</div>
                    <div class="region-value">{sp_latest_purchases}<span class="region-unit">건</span></div>
                    <div class="region-change {"positive" if sp_latest_purchases >= sp_prev_purchases else "negative"}">전주 {sp_prev_purchases}건 · 정기 시작 {sp_latest_sub_starts}건</div>
                </div>
            </div>
            <div class="chart-container">
                <canvas id="sponsorshipWeeklyChart"></canvas>
            </div>
            <div class="chart-container" style="margin-top: 24px;">
                <canvas id="sponsorshipRevenueChart"></canvas>
            </div>
            <p style="font-size: 12.5px; color: #6b6b6b; margin: 10px 4px 0;">
                ※ 주간 결제 건수는 Amplitude 이벤트(일시+정기 결제 완료 / 정기후원 시작), 월별 매출은 RevenueCat(KRW, gross) 기준.
                {rev_partial_note}
            </p>
            <div class="insight-box">
                <h3>후원 분석</h3>
                <div id="sponsorship-insight">{insights["sponsorship"]}</div>
            </div>
            <button class="collapsible" onclick="toggleCollapsible(this)">원본 데이터 보기</button>
            <div class="collapsible-content">
                <div class="data-table">
                    <table>
                        <thead><tr><th>주 시작일</th><th>결제 건수</th><th>정기 시작</th></tr></thead>
                        <tbody>{sp_table_rows}</tbody>
                    </table>
                </div>
                <div class="data-table" style="margin-top: 16px;">
                    <table>
                        <thead><tr><th>월</th><th>매출 (KRW)</th></tr></thead>
                        <tbody>{rev_table_rows}</tbody>
                    </table>
                </div>
            </div>
        </div>

        <footer>
            <p><span class="logo">Biblessia Analytics</span> 제작</p>
        </footer>
    </div>

    <script>
        // 접기/펼치기 토글
        function toggleCollapsible(btn) {{
            const content = btn.nextElementSibling;
            content.classList.toggle('active');
        }}

        // Chart.js 다크 테마 설정
        Chart.defaults.color = '#666666';
        Chart.defaults.borderColor = '#222222';
        Chart.defaults.font.family = "'Pretendard', sans-serif";

        // WAU 차트
        new Chart(document.getElementById('wauChart'), {{
            type: 'line',
            data: {{
                labels: {wau_labels},
                datasets: [{{
                    label: 'WAU',
                    data: {wau_values},
                    borderColor: '#ffffff',
                    backgroundColor: 'rgba(255, 255, 255, 0.05)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointBackgroundColor: '#ffffff',
                    pointBorderColor: '#0a0a0a',
                    pointBorderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 6
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{
                    intersect: false,
                    mode: 'index'
                }},
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ maxRotation: 45, font: {{ size: 11 }} }}
                    }},
                    y: {{
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ font: {{ size: 11 }} }}
                    }}
                }}
            }}
        }});

{pc_script}
        // WAU 지역별 차트 (한국 vs 한국 외) - 듀얼 Y축 (한국 외는 우측 축)
        new Chart(document.getElementById('wauRegionChart'), {{
            type: 'line',
            data: {{
                labels: {region_labels},
                datasets: [
                    {{
                        label: '한국',
                        data: {region_korea_json},
                        borderColor: '#ffffff',
                        backgroundColor: 'rgba(255, 255, 255, 0.05)',
                        fill: false,
                        tension: 0.4,
                        borderWidth: 2,
                        pointBackgroundColor: '#ffffff',
                        pointBorderColor: '#0a0a0a',
                        pointBorderWidth: 2,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                        yAxisID: 'y'
                    }},
                    {{
                        label: '한국 외',
                        data: {region_non_korea_json},
                        borderColor: '#00d4aa',
                        backgroundColor: 'rgba(0, 212, 170, 0.1)',
                        fill: false,
                        tension: 0.4,
                        borderWidth: 2,
                        borderDash: [4, 4],
                        pointBackgroundColor: '#00d4aa',
                        pointBorderColor: '#0a0a0a',
                        pointBorderWidth: 2,
                        pointRadius: 3,
                        pointHoverRadius: 6,
                        yAxisID: 'y1'
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{ intersect: false, mode: 'index' }},
                plugins: {{
                    legend: {{
                        display: true,
                        labels: {{ color: '#a0a0a0', font: {{ size: 12 }} }}
                    }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ maxRotation: 45, font: {{ size: 11 }} }}
                    }},
                    y: {{
                        type: 'linear',
                        position: 'left',
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ font: {{ size: 11 }}, color: '#ffffff' }},
                        title: {{ display: true, text: '한국 (명)', color: '#ffffff', font: {{ size: 11 }} }}
                    }},
                    y1: {{
                        type: 'linear',
                        position: 'right',
                        beginAtZero: true,
                        grid: {{ drawOnChartArea: false }},
                        ticks: {{ font: {{ size: 11 }}, color: '#00d4aa' }},
                        title: {{ display: true, text: '한국 외 (명)', color: '#00d4aa', font: {{ size: 11 }} }}
                    }}
                }}
            }}
        }});

        // WAU 한국 외 비중 추이
        new Chart(document.getElementById('wauRegionShareChart'), {{
            type: 'line',
            data: {{
                labels: {region_labels},
                datasets: [{{
                    label: '한국 외 비중 (%)',
                    data: {region_non_korea_share_json},
                    borderColor: '#00d4aa',
                    backgroundColor: 'rgba(0, 212, 170, 0.08)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointBackgroundColor: '#00d4aa',
                    pointBorderColor: '#0a0a0a',
                    pointBorderWidth: 2,
                    pointRadius: 3,
                    pointHoverRadius: 6
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{ intersect: false, mode: 'index' }},
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12,
                        callbacks: {{
                            label: function(context) {{ return context.parsed.y.toFixed(2) + '%'; }}
                        }}
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ maxRotation: 45, font: {{ size: 11 }} }}
                    }},
                    y: {{
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{
                            font: {{ size: 11 }},
                            callback: function(value) {{ return value + '%'; }}
                        }}
                    }}
                }}
            }}
        }});

        // NAU 차트
        new Chart(document.getElementById('nauChart'), {{
            type: 'line',
            data: {{
                labels: {nau_labels},
                datasets: [{{
                    label: 'NAU',
                    data: {nau_values},
                    borderColor: '#00d4aa',
                    backgroundColor: 'rgba(0, 212, 170, 0.08)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    pointBackgroundColor: '#00d4aa',
                    pointBorderColor: '#0a0a0a',
                    pointBorderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 6
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{
                    intersect: false,
                    mode: 'index'
                }},
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ maxRotation: 45, font: {{ size: 11 }} }}
                    }},
                    y: {{
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ font: {{ size: 11 }} }}
                    }}
                }}
            }}
        }});

        // 주간 리텐션 곡선 (전체 주차별 리텐션)
        // 관측 코호트 수가 적은 꼬리 구간(<3개)은 점선·흐린 색으로 구분 (구성 편향 착시 방지)
        const retCurveCoverage = {json.dumps(retention_curve_coverage)};
        const RET_LOW_COVERAGE = 3;
        new Chart(document.getElementById('retentionCurveChart'), {{
            type: 'line',
            data: {{
                labels: {json.dumps(retention_curve_labels)},
                datasets: [{{
                    label: '리텐션 %',
                    data: {json.dumps(retention_curve_values)},
                    borderColor: '#a0a0a0',
                    backgroundColor: 'rgba(160, 160, 160, 0.05)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 2,
                    segment: {{
                        borderDash: ctx => (retCurveCoverage[ctx.p1DataIndex] !== undefined && retCurveCoverage[ctx.p1DataIndex] < RET_LOW_COVERAGE) ? [5, 6] : undefined,
                        borderColor: ctx => (retCurveCoverage[ctx.p1DataIndex] !== undefined && retCurveCoverage[ctx.p1DataIndex] < RET_LOW_COVERAGE) ? 'rgba(160, 160, 160, 0.35)' : undefined
                    }},
                    pointBackgroundColor: ctx => (retCurveCoverage[ctx.dataIndex] !== undefined && retCurveCoverage[ctx.dataIndex] < RET_LOW_COVERAGE) ? '#0a0a0a' : '#a0a0a0',
                    pointBorderColor: ctx => (retCurveCoverage[ctx.dataIndex] !== undefined && retCurveCoverage[ctx.dataIndex] < RET_LOW_COVERAGE) ? 'rgba(160, 160, 160, 0.45)' : '#0a0a0a',
                    pointBorderWidth: 2,
                    pointRadius: 4,
                    pointHoverRadius: 7
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{
                    intersect: false,
                    mode: 'index'
                }},
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12,
                        callbacks: {{
                            label: function(context) {{
                                const cov = retCurveCoverage[context.dataIndex];
                                let label = context.parsed.y + '%';
                                if (cov !== undefined) {{
                                    label += ' · 관측 코호트 ' + cov + '개';
                                    if (cov < RET_LOW_COVERAGE) {{
                                        label += ' (저신뢰 구간)';
                                    }}
                                }}
                                return label;
                            }}
                        }}
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }}
                    }},
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{
                            callback: function(value) {{
                                return value + '%';
                            }}
                        }}
                    }}
                }}
            }}
        }});

        // 코호트별 리텐션 추이 차트 (Week 1~4 멀티라인)
        const weekTrends = {json.dumps(week_trends)};

        // X축 레이블은 Week 1 기준 (가장 많은 데이터)
        const allLabels = weekTrends[1].map(d => d.date);

        // 각 Week 데이터를 레이블에 맞춰 정렬 (없는 데이터는 null)
        function alignData(weekData, labels) {{
            const dataMap = new Map(weekData.map(d => [d.date, d.retention]));
            return labels.map(label => dataMap.get(label) ?? null);
        }}

        new Chart(document.getElementById('retentionChart'), {{
            type: 'line',
            data: {{
                labels: allLabels,
                datasets: [
                    {{
                        label: 'Week 1',
                        data: alignData(weekTrends[1], allLabels),
                        borderColor: '#00d4aa',
                        backgroundColor: 'rgba(0, 212, 170, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: false
                    }},
                    {{
                        label: 'Week 2',
                        data: alignData(weekTrends[2], allLabels),
                        borderColor: '#ffd700',
                        backgroundColor: 'rgba(255, 215, 0, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: false
                    }},
                    {{
                        label: 'Week 3',
                        data: alignData(weekTrends[3], allLabels),
                        borderColor: '#ff6b6b',
                        backgroundColor: 'rgba(255, 107, 107, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: false
                    }},
                    {{
                        label: 'Week 4',
                        data: alignData(weekTrends[4], allLabels),
                        borderColor: '#4ecdc4',
                        backgroundColor: 'rgba(78, 205, 196, 0.1)',
                        borderWidth: 2,
                        tension: 0.3,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: false
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                spanGaps: false,
                plugins: {{
                    legend: {{
                        display: true,
                        position: 'top',
                        labels: {{
                            color: '#a0a0a0',
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 20
                        }}
                    }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12,
                        callbacks: {{
                            label: function(context) {{
                                if (context.parsed.y === null) return null;
                                return context.dataset.label + ': ' + context.parsed.y + '%';
                            }}
                        }}
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ display: false }},
                        ticks: {{ maxRotation: 45, font: {{ size: 10 }}, color: '#a0a0a0' }}
                    }},
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{
                            color: '#a0a0a0',
                            callback: function(value) {{
                                return value + '%';
                            }}
                        }}
                    }}
                }}
            }}
        }});

        // 후원: 주간 결제 건수 (막대 = 전체 결제, 선 = 정기 시작)
        new Chart(document.getElementById('sponsorshipWeeklyChart'), {{
            type: 'bar',
            data: {{
                labels: {sp_labels},
                datasets: [{{
                    label: '결제 건수 (일시+정기)',
                    data: {sp_purchases},
                    backgroundColor: 'rgba(0, 212, 170, 0.35)',
                    borderColor: '#00d4aa',
                    borderWidth: 1,
                    borderRadius: 3,
                    order: 2
                }}, {{
                    label: '정기후원 시작',
                    data: {sp_sub_starts},
                    type: 'line',
                    borderColor: '#ffffff',
                    backgroundColor: 'rgba(255, 255, 255, 0.08)',
                    tension: 0.4,
                    borderWidth: 2,
                    pointBackgroundColor: '#ffffff',
                    pointBorderColor: '#0a0a0a',
                    pointBorderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 6,
                    order: 1
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{ intersect: false, mode: 'index' }},
                plugins: {{
                    legend: {{
                        display: true,
                        position: 'top',
                        labels: {{ color: '#a0a0a0', usePointStyle: true, pointStyle: 'circle', padding: 20 }}
                    }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ maxRotation: 45, font: {{ size: 11 }} }}
                    }},
                    y: {{
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ font: {{ size: 11 }} }}
                    }}
                }}
            }}
        }});

        // 후원: 월별 매출 (RevenueCat, KRW)
        new Chart(document.getElementById('sponsorshipRevenueChart'), {{
            type: 'bar',
            data: {{
                labels: {rev_labels},
                datasets: [{{
                    label: '월 매출 (KRW)',
                    data: {rev_values},
                    backgroundColor: 'rgba(0, 212, 170, 0.35)',
                    borderColor: '#00d4aa',
                    borderWidth: 1,
                    borderRadius: 3
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{ display: false }},
                    tooltip: {{
                        backgroundColor: '#1a1a1a',
                        titleColor: '#ffffff',
                        bodyColor: '#a0a0a0',
                        borderColor: '#333333',
                        borderWidth: 1,
                        cornerRadius: 8,
                        padding: 12,
                        callbacks: {{
                            label: function(ctx) {{
                                return '₩' + Math.round(ctx.parsed.y).toLocaleString();
                            }}
                        }}
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{ font: {{ size: 11 }} }}
                    }},
                    y: {{
                        beginAtZero: true,
                        grid: {{ color: '#1a1a1a' }},
                        ticks: {{
                            font: {{ size: 11 }},
                            callback: function(value) {{
                                return (value / 10000).toLocaleString() + '만';
                            }}
                        }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>
'''
    return html


def main():
    # 최신 Excel 파일 찾기
    excel_path = find_latest_excel()
    print(f"Reading: {excel_path}")

    # 데이터 추출
    data = extract_all_data(excel_path)

    # 커맨드라인 옵션 파싱
    title = None
    json_mode = False

    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "-j":
            json_mode = True
        elif sys.argv[i] == "--title" and i + 1 < len(sys.argv):
            title = sys.argv[i + 1]
            i += 1
        i += 1

    # JSON 모드
    if json_mode:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return

    # 타이틀 자동 생성 (지정되지 않은 경우)
    if title is None:
        title = get_week_title()
    print(f"Report title: {title}")

    # HTML 생성
    html = generate_html(data, title=title)

    # 파일 저장
    today = datetime.now().strftime("%Y-%m-%d")
    output_path = REPORTS_DIR / f"analysis_report_{today}.html"
    output_path.write_text(html, encoding="utf-8")
    print(f"Report saved: {output_path}")

    return data


if __name__ == "__main__":
    main()
