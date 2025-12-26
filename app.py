"""
PDF 对比工具 - Flask 应用主入口
"""
import os
import uuid
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from pdf_processor import PDFProcessor
from diff_engine import DiffEngine
from annotator import Annotator
import io
import base64
from PIL import Image

app = Flask(__name__)

# 配置
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 最大 50MB
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


def allowed_file(filename):
    """检查文件是否为允许的类型"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def image_to_base64(img: Image.Image) -> str:
    """将 PIL Image 转换为 base64 字符串"""
    buffer = io.BytesIO()
    img.convert('RGB').save(buffer, format='PNG')
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode('utf-8')


@app.route('/')
def index():
    """主页"""
    return render_template('index.html')


@app.route('/api/compare', methods=['POST'])
def compare_pdfs():
    """比较两个 PDF 文件"""
    # 检查文件
    if 'pdf1' not in request.files or 'pdf2' not in request.files:
        return jsonify({'error': '请上传两个 PDF 文件'}), 400
    
    pdf1 = request.files['pdf1']
    pdf2 = request.files['pdf2']
    
    if pdf1.filename == '' or pdf2.filename == '':
        return jsonify({'error': '请选择文件'}), 400
    
    if not (allowed_file(pdf1.filename) and allowed_file(pdf2.filename)):
        return jsonify({'error': '只支持 PDF 文件'}), 400
    
    # 获取参数
    dpi = int(request.form.get('dpi', 150))
    view_mode = request.form.get('view_mode', 'side_by_side')  # side_by_side 或 merged
    
    try:
        # 保存临时文件
        session_id = str(uuid.uuid4())
        pdf1_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{session_id}_1.pdf')
        pdf2_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{session_id}_2.pdf')
        
        pdf1.save(pdf1_path)
        pdf2.save(pdf2_path)
        
        # 处理 PDF
        result = process_comparison(pdf1_path, pdf2_path, dpi, view_mode)
        
        # 清理临时文件
        os.remove(pdf1_path)
        os.remove(pdf2_path)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': f'处理失败: {str(e)}'}), 500


def process_comparison(pdf1_path: str, pdf2_path: str, dpi: int, view_mode: str) -> dict:
    """
    处理 PDF 对比
    
    Args:
        pdf1_path: 第一个 PDF 路径
        pdf2_path: 第二个 PDF 路径
        dpi: 渲染分辨率
        view_mode: 视图模式
        
    Returns:
        对比结果字典
    """
    with PDFProcessor(pdf1_path) as proc1, PDFProcessor(pdf2_path) as proc2:
        diff_engine = DiffEngine()
        annotator = Annotator(dpi=dpi)
        
        # 获取页数
        max_pages = max(proc1.page_count, proc2.page_count)
        
        pages = []
        total_diffs = 0
        
        for page_num in range(max_pages):
            page_result = {
                'page': page_num + 1,
                'has_diff': False,
                'diff_count': 0,
                'text_diffs': [],
                'images': {}
            }
            
            # 检查页面是否存在
            has_page1 = page_num < proc1.page_count
            has_page2 = page_num < proc2.page_count
            
            if has_page1 and has_page2:
                # 两边都有页面，进行对比
                img1 = proc1.render_page(page_num, dpi)
                img2 = proc2.render_page(page_num, dpi)
                
                # 获取逐行文本（用于精确对比）
                lines1 = proc1.get_text_lines(page_num)
                lines2 = proc2.get_text_lines(page_num)
                
                # 获取表格单元格
                cells1 = proc1.get_table_cells(page_num)
                cells2 = proc2.get_table_cells(page_num)
                
                # 逐行文本差异检测
                line_diffs = diff_engine.compare_text_lines(lines1, lines2)
                
                # 表格单元格差异检测
                cell_diffs = diff_engine.compare_table_cells(cells1, cells2)
                
                # 合并差异结果
                text_diffs = line_diffs + cell_diffs
                
                # 图像差异检测
                diff_img, visual_diffs = diff_engine.compare_images(img1, img2)
                
                # 转换差异为可序列化格式
                text_diffs_data = []
                for diff in text_diffs:
                    text_diffs_data.append({
                        'type': diff.type,
                        'text1': diff.text1,
                        'text2': diff.text2,
                        'position': diff.position
                    })
                
                visual_diffs_data = []
                for diff in visual_diffs:
                    visual_diffs_data.append({
                        'bbox': diff.bbox,
                        'intensity': diff.intensity
                    })
                
                # 标注差异
                img1_annotated = annotator.annotate_differences(
                    img1, text_diffs_data, visual_diffs_data, 'left'
                )
                img2_annotated = annotator.annotate_differences(
                    img2, text_diffs_data, visual_diffs_data, 'right'
                )
                
                # 根据视图模式生成图像
                if view_mode == 'side_by_side':
                    result_img = annotator.create_side_by_side(img1_annotated, img2_annotated)
                else:  # merged
                    # 合并视图传递差异数据进行标注
                    result_img = annotator.create_merged_view(img1, img2, text_diffs_data, visual_diffs_data)
                
                page_result['images']['combined'] = image_to_base64(result_img)
                page_result['images']['left'] = image_to_base64(img1_annotated)
                page_result['images']['right'] = image_to_base64(img2_annotated)
                page_result['images']['diff'] = image_to_base64(diff_img)
                
                # 添加像素坐标信息（用于前端高亮定位）
                scale = dpi / 72
                left_img_width = img1.width  # 左图宽度（用于计算右图偏移）
                gap = 20  # 左右图间距
                
                for diff_data in text_diffs_data:
                    if diff_data.get('position'):
                        pos = diff_data['position']
                        diff_data['pixel_position'] = {
                            'x': int(pos['x0'] * scale),
                            'y': int(pos['y0'] * scale),
                            'width': int((pos['x1'] - pos['x0']) * scale),
                            'height': int((pos['y1'] - pos['y0']) * scale)
                        }
                
                # 添加视图布局信息
                page_result['layout'] = {
                    'left_width': int(img1.width),
                    'right_offset': int(img1.width + gap),  # 右图在左右对比视图中的 X 偏移
                    'gap': gap
                }
                
                page_result['text_diffs'] = text_diffs_data
                page_result['diff_count'] = len(text_diffs_data) + len(visual_diffs_data)
                page_result['has_diff'] = page_result['diff_count'] > 0
                
            elif has_page1:
                # 只有第一个文件有这页
                img1 = proc1.render_page(page_num, dpi)
                page_result['images']['left'] = image_to_base64(img1)
                page_result['images']['combined'] = image_to_base64(img1)
                page_result['has_diff'] = True
                page_result['diff_count'] = 1
                page_result['text_diffs'] = [{
                    'type': 'delete',
                    'text1': f'第 {page_num + 1} 页在第二个文件中不存在',
                    'text2': '',
                    'position': None
                }]
                
            else:
                # 只有第二个文件有这页
                img2 = proc2.render_page(page_num, dpi)
                page_result['images']['right'] = image_to_base64(img2)
                page_result['images']['combined'] = image_to_base64(img2)
                page_result['has_diff'] = True
                page_result['diff_count'] = 1
                page_result['text_diffs'] = [{
                    'type': 'add',
                    'text1': '',
                    'text2': f'第 {page_num + 1} 页是新增页面',
                    'position': None
                }]
            
            total_diffs += page_result['diff_count']
            pages.append(page_result)
        
        return {
            'success': True,
            'total_pages': max_pages,
            'total_diffs': total_diffs,
            'pdf1_pages': proc1.page_count,
            'pdf2_pages': proc2.page_count,
            'pages': pages
        }


@app.route('/api/health')
def health():
    """健康检查"""
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=9090)
