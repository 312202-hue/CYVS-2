from flask import Flask, request, jsonify, render_template, session, redirect, url_for, Response
from datetime import datetime
import hashlib
import uuid
import os
import requests
import pandas as pd
import io

app = Flask(__name__, template_folder='templates')
app.config['SECRET_KEY'] = os.urandom(24)

# ======================= 配置雲端 Firebase 網址 =======================
FIREBASE_URL = "https://attendance-system-eea62-default-rtdb.firebaseio.com/"
# ======================================================================

DEFAULT_SCHEDULE = {
    "periods": [
        {"name": "第一節", "start": "08:00:00", "late": "08:10:00", "end": "08:50:00"},
        {"name": "第二節", "start": "09:00:00", "late": "09:10:00", "end": "09:50:00"},
        {"name": "第三節", "start": "10:00:00", "late": "10:10:00", "end": "10:50:00"},
        {"name": "第四節", "start": "11:00:00", "late": "11:10:00", "end": "11:50:00"},
        {"name": "第五節", "start": "12:40:00", "late": "12:50:00", "end": "13:30:00"},
        {"name": "第六節", "start": "13:40:00", "late": "13:50:00", "end": "14:30:00"},
        {"name": "第七節", "start": "14:45:00", "late": "14:55:00", "end": "15:35:00"},
        {"name": "第八節", "start": "15:45:00", "late": "15:55:00", "end": "16:35:00"},
        {"name": "第九節", "start": "16:40:00", "late": "16:50:00", "end": "17:30:00"}
    ]
}

def get_class_status_safe(time_str, target_date_str=None):
    try:
        current_time = datetime.strptime(time_str, "%H:%M:%S").time()
    except Exception:
        return "未知時間狀態"
        
    if target_date_str:
        try:
            weekday = datetime.strptime(target_date_str, "%Y-%m-%d").isoweekday()
        except Exception:
            weekday = datetime.now().isoweekday()
    else:
        weekday = datetime.now().isoweekday()
        
    weekday_map = {1: "星期一", 2: "星期二", 3: "星期三", 4: "星期四", 5: "星期五", 6: "星期六", 7: "星期日"}
    day_name = weekday_map.get(weekday, "未知曜日")

    course_table = {
        "第一節": {1: "行動裝置應用實習", 2: "電子學複習", 3: "體育", 4: "電子學實習", 5: "電子學", 6: "電學大本營"},
        "第二節": {1: "行動裝置應用實習", 2: "電子學複習", 3: "基礎電路學", 4: "電子學實習", 5: "英文", 6: "電學大本營"},
        "第三節": {1: "行動裝置應用實習", 2: "微處理機", 3: "基礎電路學", 4: "彈性學習", 5: "微處理機", 6: "說文解字"},
        "第四節": {1: "國際人文視野", 2: "微處理機", 3: "國際人文視野", 4: "彈性學習", 5: "體育", 6: "趣味數學"},
        "第五節": {1: "單晶片微處理機實習", 2: "地理", 3: "進階數學", 4: "團體活動", 5: "地理", 6: "生活英文"},
        "第六節": {1: "單晶片微處理機實習", 2: "電子學", 3: "數學", 4: "團體活動", 5: "英文", 6: "綜合活動"},
        "第七節": {1: "單晶片微處理機實習", 2: "國文", 3: "國文", 4: "國文", 5: "數學", 6: "生活英文"},
        "第八節": {1: "數位邏輯輔導", 2: "電子學輔導", 3: "電子學輔導", 4: "休息", 5: "程式語言", 6: "學權達人"},
        "第九節": {1: "數位邏輯輔導", 2: "趣味數學", 3: "說文解字", 4: "休息", 5: "程式語言", 6: "休息"}
    }

    schedule = DEFAULT_SCHEDULE
    try:
        res = requests.get(f"{FIREBASE_URL}schedule.json", timeout=3)
        sched_data = res.json()
        if sched_data and "periods" in sched_data:
            schedule = sched_data
    except Exception:
        pass

    for p in schedule.get("periods", []):
        try:
            start = datetime.strptime(p["start"], "%H:%M:%S").time()
            late = datetime.strptime(p["late"], "%H:%M:%S").time()
            end = datetime.strptime(p["end"], "%H:%M:%S").time()
            
            if start <= current_time <= end:
                course_name = course_table.get(p["name"], {}).get(weekday, "下課時間")
                status = "遲到" if current_time > late else "正常"
                return f"{day_name} {p['name']} 【{course_name}】 {status}"
        except Exception:
            continue

    return f"{day_name} 非上課時間 (測試點名)"

def update_firebase_token():
    new_token = hashlib.md5(str(uuid.uuid4()).encode()).hexdigest()
    try:
        requests.put(f"{FIREBASE_URL}current_token.json", json={"token": new_token}, timeout=5)
    except Exception:
        pass
    return new_token

@app.route('/')
def login_page():
    return render_template('login.html')

@app.route('/admin')
def admin_page():
    if not session.get('is_admin_authenticated'):
        return redirect(url_for('login_page'))
    update_firebase_token()
    return render_template('dashboard.html')

@app.route('/api/redirect/history')
def redirect_history():
    if not session.get('is_admin_authenticated'): 
        return redirect(url_for('login_page'))
    return render_template('history.html')

@app.route('/api/redirect/schedule')
def redirect_schedule():
    if not session.get('is_admin_authenticated'): 
        return redirect(url_for('login_page'))
    return render_template('schedule.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('is_admin_authenticated', None)
    return redirect(url_for('login_page'))

@app.route('/api/admin/login', methods=['POST'])
def admin_login_auth():
    data = request.json or {}
    if data.get('password') == "admin888":
        session['is_admin_authenticated'] = True
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error"}), 401

@app.route('/api/get_token', methods=['GET'])
def fetch_token():
    try:
        res = requests.get(f"{FIREBASE_URL}current_token.json", timeout=5)
        token_data = res.json()
        if token_data and "token" in token_data:
            return jsonify({"token": token_data["token"]}), 200
    except Exception:
        pass
    return jsonify({"status": "error", "message": "無法取得驗證碼"}), 500

@app.route('/api/admin/export_csv', methods=['GET'])
def export_csv():
    if not session.get('is_admin_authenticated'):
        return "Unauthorized", 401
    
    target_date = request.args.get('date')
    if not target_date:
        return "Missing date", 400
        
    try:
        res = requests.get(f"{FIREBASE_URL}attendance/{target_date}.json", timeout=5)
        records = res.json() or {}
        export_data = []
        
        if isinstance(records, dict) and records:
            sorted_keys = sorted(records.keys(), key=lambda x: int(x) if x.isdigit() else 999)
            
            for student_id in sorted_keys:
                info = records[student_id]
                if isinstance(info, dict):
                    sign_time = info.get("time", "00:00:00")
                    status_text = get_class_status_safe(sign_time, target_date)
                    
                    export_data.append({
                        "日期": target_date,
                        "座號": f"{student_id} 號",
                        "簽到時間": sign_time,
                        "詳細課表判定狀態": status_text,
                        "防代簽設備碼": info.get("device", "無"),
                        "異常代簽警報": "是" if info.get("alert") else "否"
                    })
        
        if not export_data:
            export_data.append({"提示": f"選定日期 {target_date} 雲端無簽到數據"})
            
        df = pd.DataFrame(export_data)
        
        # 🚀 使用 BytesIO 二進位流強制封裝，徹底解決 Windows Excel 直接雙擊打開的亂碼問題
        csv_buffer = io.BytesIO()
        df.to_csv(csv_buffer, index=False, encoding='cp950', errors='replace')
        
        return Response(
            csv_buffer.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-disposition": f"attachment; filename=Attendance_Log_{target_date}.csv",
                "Content-Type": "text/csv; charset=cp950"
            }
        )
    except Exception as e:
        return f"匯出錯誤報告: {str(e)}", 500

@app.route('/api/admin/schedule', methods=['GET', 'POST'])
def handle_schedule():
    if not session.get('is_admin_authenticated'):
        return jsonify({"error": "Unauthorized"}), 401
    if request.method == 'GET':
        try:
            res = requests.get(f"{FIREBASE_URL}schedule.json", timeout=5)
            return jsonify(res.json() or DEFAULT_SCHEDULE)
        except Exception:
            return jsonify(DEFAULT_SCHEDULE)
    else:
        data = request.json or {}
        try:
            requests.put(f"{FIREBASE_URL}schedule.json", json=data, timeout=5)
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route('/api/admin/delete', methods=['POST'])
def delete_attendance_record():
    if not session.get('is_admin_authenticated'):
        return jsonify({"error": "Unauthorized"}), 401
    data = request.json or {}
    target_date = data.get('date')
    student_id = data.get('student_id')
    try:
        requests.delete(f"{FIREBASE_URL}attendance/{target_date}/{student_id}.json", timeout=5)
        return jsonify({"status": "success"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)