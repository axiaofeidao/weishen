from flask import Flask, render_template, request, redirect, url_for, jsonify
import os
import base64
import json
import ssl
import re
from datetime import datetime
from bs4 import BeautifulSoup
from openpyxl import load_workbook

try:
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen
except ImportError:
    from urllib2 import Request, urlopen, HTTPError

context = ssl._create_unverified_context()

APPCODE = 'your_appcode'
REQUEST_URL = 'https://form.market.alicloudapi.com/api/predict/ocr_table_parse'

app = Flask(__name__)
app.config['STATIC_FOLDER'] = 'static'
app.config['UPLOAD_FOLDER'] = os.path.join(app.config['STATIC_FOLDER'], 'uploads')
app.config['DATA_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), '卫生分数据')
app.config['EXCEL_FILE'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), '计算机233寝室卫生分.xlsx')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

app.static_folder = app.config['STATIC_FOLDER']

for folder in [app.config['UPLOAD_FOLDER'], app.config['DATA_FOLDER']]:
    if not os.path.exists(folder):
        os.makedirs(folder)

@app.route('/')
def index():
    files = []
    if os.path.exists(app.config['UPLOAD_FOLDER']):
        files = os.listdir(app.config['UPLOAD_FOLDER'])
    return render_template('index.html', files=files)

@app.route('/manage')
def manage():
    return render_template('manage.html')

def get_img(img_file):
    """将本地图片转成base64编码的字符串"""
    with open(img_file, 'rb') as f:
        data = f.read()
    encodestr = base64.b64encode(data).decode('utf-8')
    return encodestr

def posturl(headers, body):
    """发送请求，获取识别结果"""
    try:
        params = json.dumps(body).encode(encoding='UTF8')
        req = Request(REQUEST_URL, params, headers)
        r = urlopen(req, context=context)
        html = r.read()
        return html.decode("utf8")
    except HTTPError as e:
        error_msg = e.read().decode("utf8")
        return json.dumps({'error': f'{e.code}: {error_msg}'})

def recognize_table(image_path):
    """调用阿里云市场表格识别API"""
    img = get_img(image_path)
    
    params = {
        'image': img,
        'configure': {
            'format': 'json',
            'dir_assure': 'true',
            'line_less': 'false'
        }
    }
    
    headers = {
        'Authorization': 'APPCODE %s' % APPCODE,
        'Content-Type': 'application/json; charset=UTF-8'
    }
    
    response = posturl(headers, params)
    try:
        return json.loads(response)
    except:
        return {'error': '响应解析失败', 'raw_response': response}

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return redirect(request.url)
    file = request.files['file']
    if file.filename == '':
        return redirect(request.url)
    if file:
        filename = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filename)
        
        result = recognize_table(filename)
        
        files = []
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            files = os.listdir(app.config['UPLOAD_FOLDER'])
        
        return render_template('index.html', files=files, result=result)

@app.route('/delete/<filename>', methods=['DELETE'])
def delete_file(filename):
    """删除上传的文件"""
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            os.remove(file_path)
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': '文件不存在'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

def parse_score_file(file_path, building):
    """解析卫生分文件，返回房间号+床位号到分数的映射"""
    score_map = {}
    
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    
    if ext == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        return parse_score_data(content, building)
    
    return score_map

def parse_score_data(content, building):
    """解析卫生分文本数据，返回房间号+床位号到分数的映射"""
    score_map = {}
    
    if '<table' in content.lower():
        soup = BeautifulSoup(content, 'html.parser')
        rows = soup.find_all('tr')
        
        for row in rows:
            cells = row.find_all('td')
            cell_count = len(cells)
            
            if cell_count < 5:
                continue
            
            room_positions = []
            for i in range(cell_count):
                text = cells[i].get_text(strip=True)
                if '~' in text and text.replace('~', '').replace('.', '').replace(' ', '').isdigit():
                    room_positions.append(i)
            
            if not room_positions:
                continue
            
            if len(room_positions) >= 2:
                group_size = room_positions[1] - room_positions[0]
            elif cell_count >= 12:
                group_size = 6
            else:
                group_size = 5
            
            for pos in room_positions:
                room = cells[pos].get_text(strip=True)
                if not room or '~' not in room:
                    continue
                
                parts = room.split('~')
                bld = parts[0]
                room_num = parts[1]
                
                bed_start = pos + 2
                
                if group_size == 6:
                    for bed_idx in range(4):
                        cell_idx = bed_start + bed_idx
                        if cell_idx < cell_count:
                            score = cells[cell_idx].get_text(strip=True)
                            if score:
                                score_map[(bld, room_num, str(bed_idx + 1))] = score
                elif group_size == 5:
                    for bed_idx in range(3):
                        cell_idx = bed_start + bed_idx
                        if cell_idx < cell_count:
                            score = cells[cell_idx].get_text(strip=True)
                            if score:
                                score_map[(bld, room_num, str(bed_idx + 1))] = score
                else:
                    remaining = cell_count - bed_start
                    for bed_idx in range(min(remaining, 4)):
                        cell_idx = bed_start + bed_idx
                        score = cells[cell_idx].get_text(strip=True)
                        if score:
                            score_map[(bld, room_num, str(bed_idx + 1))] = score
    else:
        lines = content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if '~' in line:
                parts = line.split()
                if len(parts) >= 2:
                    room_info = parts[0]
                    if '~' in room_info:
                        bld, room_num = room_info.split('~', 1)
                        beds = parts[1:]
                        for idx, score in enumerate(beds[:4], 1):
                            if score:
                                score_map[(bld, room_num, str(idx))] = score
    
    return score_map

def get_week_column(week, time):
    """根据周次和次数返回Excel列索引"""
    try:
        week_num = int(week)
        if week_num < 1 or week_num > 16:
            return None
        
        col_idx = (week_num - 1) * 2 + 3
        
        if time == '2':
            col_idx += 1
        
        return col_idx
    except ValueError:
        return None

def update_excel_scores(score_map, week, time):
    """更新Excel文件中的卫生分数据"""
    if not os.path.exists(app.config['EXCEL_FILE']):
        return {'success': False, 'error': 'Excel文件不存在'}
    
    wb = load_workbook(app.config['EXCEL_FILE'])
    ws = wb.active
    
    col_idx = get_week_column(week, time)
    if col_idx is None:
        return {'success': False, 'error': '无效的周次或次数'}
    
    updated_details = []
    not_found = []
    updated_count = 0
    
    dorm_col = 35
    
    for row_idx in range(3, ws.max_row + 1):
        name = ws.cell(row=row_idx, column=2).value
        building = str(ws.cell(row=row_idx, column=dorm_col).value).strip() if ws.cell(row=row_idx, column=dorm_col).value else ''
        room_num = str(ws.cell(row=row_idx, column=dorm_col + 1).value).strip() if ws.cell(row=row_idx, column=dorm_col + 1).value else ''
        bed_num = str(ws.cell(row=row_idx, column=dorm_col + 2).value).strip() if ws.cell(row=row_idx, column=dorm_col + 2).value else ''
        
        if building and room_num and bed_num:
            key = (building, room_num, bed_num)
            if key in score_map:
                score = score_map[key]
                try:
                    score_val = float(score) if score and score != '0' else 0
                    ws.cell(row=row_idx, column=col_idx, value=score_val)
                    updated_count += 1
                    updated_details.append({
                        'name': name,
                        'building': building,
                        'room': room_num,
                        'bed': bed_num,
                        'score': score_val
                    })
                except ValueError:
                    not_found.append(f"{name} (分数格式错误: {score})")
    
    wb.save(app.config['EXCEL_FILE'])
    
    return {
        'success': True,
        'updated_count': updated_count,
        'details': updated_details[:20],
        'not_found': not_found
    }

@app.route('/api/upload-score', methods=['POST'])
def upload_score():
    """上传卫生分数据并更新Excel"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '未选择文件'})
        
        file = request.files['file']
        building = request.form.get('building', '')
        week = request.form.get('week', '')
        time = request.form.get('time', '')
        
        if not file or file.filename == '':
            return jsonify({'success': False, 'error': '未选择文件'})
        
        if not building or not week or not time:
            return jsonify({'success': False, 'error': '请填写所有必填项'})
        
        building_folder = os.path.join(app.config['DATA_FOLDER'], f'{building}号楼')
        if not os.path.exists(building_folder):
            os.makedirs(building_folder)
        
        ext = os.path.splitext(file.filename)[1]
        new_filename = f'{building}号楼第{week}周第{time}次卫生分{ext}'
        file_path = os.path.join(building_folder, new_filename)
        
        if os.path.exists(file_path):
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            new_filename = f'{building}号楼第{week}周第{time}次卫生分_{timestamp}{ext}'
            file_path = os.path.join(building_folder, new_filename)
        
        file.save(file_path)
        
        score_map = parse_score_file(file_path, building)
        
        if not score_map:
            return jsonify({'success': False, 'error': '无法解析文件内容，请检查文件格式'})
        
        result = update_excel_scores(score_map, week, time)
        
        if result['success']:
            result['message'] = f'成功更新 {result["updated_count"]} 条卫生分记录'
            result['file_path'] = file_path
        else:
            result['message'] = result.get('error', '更新失败')
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

import glob

def find_existing_score_file(building, week, time):
    """查找是否已存在同楼栋同周次同次数的卫生分文件"""
    building_folder = os.path.join(app.config['DATA_FOLDER'], f'{building}号楼')
    if not os.path.exists(building_folder):
        return None
    
    pattern = os.path.join(building_folder, f'{building}号楼第{week}周第{time}次卫生分*.txt')
    existing_files = glob.glob(pattern)
    
    if existing_files:
        return existing_files[0]
    return None

def replace_existing_score_file(existing_path, building, week, time, content):
    """替换已有的卫生分文件，返回新文件路径"""
    if os.path.exists(existing_path):
        os.remove(existing_path)
    
    building_folder = os.path.dirname(existing_path)
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f'{building}号楼第{week}周第{time}次卫生分_{timestamp}.txt'
    new_path = os.path.join(building_folder, filename)
    
    with open(new_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return new_path

@app.route('/api/upload-score-text', methods=['POST'])
def upload_score_text():
    """接收文本格式的卫生分数据并更新Excel"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'success': False, 'error': '未收到数据'})
        
        building = data.get('building', '').strip()
        week = data.get('week', '')
        time = data.get('time', '')
        content = data.get('data', '').strip()
        force_replace = data.get('force_replace', False)
        
        if not building or not week or not time or not content:
            return jsonify({'success': False, 'error': '请填写所有必填项'})
        
        try:
            week_num = int(week)
            if week_num < 1 or week_num > 16:
                return jsonify({'success': False, 'error': '周次必须在1-16之间'})
        except ValueError:
            return jsonify({'success': False, 'error': '周次格式错误'})
        
        if time not in ['1', '2']:
            return jsonify({'success': False, 'error': '检查次数必须为1或2'})
        
        existing_file = find_existing_score_file(building, week, time)
        is_duplicate = existing_file is not None
        
        if is_duplicate and not force_replace:
            return jsonify({
                'success': False,
                'is_duplicate': True,
                'error': f'检测到重复数据：{building}号楼第{week}周第{time}次卫生分已存在！',
                'existing_file': os.path.basename(existing_file),
                'message': f'检测到重复数据：{building}号楼第{week}周第{time}次卫生分已存在（{os.path.basename(existing_file)}），是否替换？'
            })
        
        building_folder = os.path.join(app.config['DATA_FOLDER'], f'{building}号楼')
        if not os.path.exists(building_folder):
            os.makedirs(building_folder)
        
        if is_duplicate and force_replace:
            file_path = replace_existing_score_file(existing_file, building, week, time, content)
        else:
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            filename = f'{building}号楼第{week}周第{time}次卫生分_{timestamp}.txt'
            file_path = os.path.join(building_folder, filename)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        score_map = parse_score_data(content, building)
        
        if not score_map:
            return jsonify({'success': False, 'error': '无法解析数据内容，请检查格式是否正确'})
        
        result = update_excel_scores(score_map, week, time)
        
        if result['success']:
            result['message'] = f'成功更新 {result["updated_count"]} 条卫生分记录'
            result['file_path'] = file_path
            if is_duplicate and force_replace:
                result['message'] = f'已替换旧数据，成功更新 {result["updated_count"]} 条卫生分记录'
                result['replaced'] = True
        else:
            result['message'] = result.get('error', '更新失败')
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/stats')
def get_stats():
    """获取统计数据"""
    try:
        if not os.path.exists(app.config['EXCEL_FILE']):
            return jsonify({'success': False, 'error': 'Excel文件不存在'})
        
        wb = load_workbook(app.config['EXCEL_FILE'])
        ws = wb.active
        
        total_students = 0
        scores = []
        
        for row_idx in range(3, ws.max_row + 1):
            name = ws.cell(row=row_idx, column=2).value
            if name:
                total_students += 1
        
        return jsonify({
            'success': True,
            'total_students': total_students
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    app.run(debug=True)
