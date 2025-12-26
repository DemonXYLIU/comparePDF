"""
PDF 处理模块
负责 PDF 页面渲染和文本提取
"""
import fitz  # PyMuPDF
from PIL import Image
import io
from typing import List, Tuple, Optional


class PDFProcessor:
    """PDF 处理器类"""
    
    def __init__(self, pdf_path: str):
        """
        初始化 PDF 处理器
        
        Args:
            pdf_path: PDF 文件路径
        """
        self.pdf_path = pdf_path
        self.doc = fitz.open(pdf_path)
    
    @property
    def page_count(self) -> int:
        """获取 PDF 页数"""
        return len(self.doc)
    
    def render_page(self, page_num: int, dpi: int = 150) -> Image.Image:
        """
        将指定页面渲染为图像
        
        Args:
            page_num: 页码（从 0 开始）
            dpi: 渲染分辨率
            
        Returns:
            PIL Image 对象
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        # 计算缩放因子
        zoom = dpi / 72
        matrix = fitz.Matrix(zoom, zoom)
        
        # 渲染页面
        pix = page.get_pixmap(matrix=matrix)
        
        # 转换为 PIL Image
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        
        return img
    
    def extract_text(self, page_num: int) -> str:
        """
        提取指定页面的文本内容
        
        Args:
            page_num: 页码（从 0 开始）
            
        Returns:
            页面文本内容
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        return page.get_text()
    
    def get_text_blocks(self, page_num: int) -> List[dict]:
        """
        获取页面的文本块信息（包含位置）
        
        Args:
            page_num: 页码（从 0 开始）
            
        Returns:
            文本块列表，每个块包含 bbox 和 text
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        blocks = page.get_text("dict")["blocks"]
        
        result = []
        for block in blocks:
            if block.get("type") == 0:  # 文本块
                bbox = block["bbox"]
                lines = block.get("lines", [])
                text = ""
                for line in lines:
                    for span in line.get("spans", []):
                        text += span.get("text", "")
                    text += "\n"
                
                result.append({
                    "bbox": {
                        "x0": bbox[0],
                        "y0": bbox[1],
                        "x1": bbox[2],
                        "y1": bbox[3]
                    },
                    "text": text.strip()
                })
        
        return result
    
    def get_page_size(self, page_num: int) -> Tuple[float, float]:
        """
        获取页面尺寸
        
        Args:
            page_num: 页码（从 0 开始）
            
        Returns:
            (宽度, 高度) 元组
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        return page.rect.width, page.rect.height
    
    def close(self):
        """关闭 PDF 文档"""
        self.doc.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def get_text_lines(self, page_num: int) -> List[dict]:
        """
        获取页面的逐行文本信息（包含位置）
        
        Args:
            page_num: 页码（从 0 开始）
            
        Returns:
            行文本列表，每行包含 bbox 和 text
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        blocks = page.get_text("dict")["blocks"]
        
        result = []
        for block in blocks:
            if block.get("type") == 0:  # 文本块
                lines = block.get("lines", [])
                for line in lines:
                    line_bbox = line.get("bbox", [0, 0, 0, 0])
                    line_text = ""
                    for span in line.get("spans", []):
                        line_text += span.get("text", "")
                    
                    if line_text.strip():
                        result.append({
                            "bbox": {
                                "x0": line_bbox[0],
                                "y0": line_bbox[1],
                                "x1": line_bbox[2],
                                "y1": line_bbox[3]
                            },
                            "text": line_text.strip()
                        })
        
        return result
    
    def get_table_cells(self, page_num: int) -> List[dict]:
        """
        获取页面中的表格单元格信息
        
        Args:
            page_num: 页码（从 0 开始）
            
        Returns:
            单元格列表，每个单元格包含 bbox, text, row, col
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"页码 {page_num} 超出范围 (0-{self.page_count - 1})")
        
        page = self.doc[page_num]
        cells = []
        
        try:
            # 使用 PyMuPDF 的表格检测功能
            tables = page.find_tables()
            
            for table_idx, table in enumerate(tables):
                # 获取表格的单元格
                for row_idx, row in enumerate(table.extract()):
                    for col_idx, cell_text in enumerate(row):
                        if cell_text:
                            # 获取单元格的边界框
                            try:
                                cell_bbox = table.cells[row_idx * len(row) + col_idx]
                                cells.append({
                                    "bbox": {
                                        "x0": cell_bbox[0],
                                        "y0": cell_bbox[1],
                                        "x1": cell_bbox[2],
                                        "y1": cell_bbox[3]
                                    },
                                    "text": str(cell_text).strip(),
                                    "table_idx": table_idx,
                                    "row": row_idx,
                                    "col": col_idx
                                })
                            except (IndexError, AttributeError):
                                # 如果无法获取精确边界框，使用表格边界
                                cells.append({
                                    "bbox": {
                                        "x0": table.bbox[0],
                                        "y0": table.bbox[1],
                                        "x1": table.bbox[2],
                                        "y1": table.bbox[3]
                                    },
                                    "text": str(cell_text).strip(),
                                    "table_idx": table_idx,
                                    "row": row_idx,
                                    "col": col_idx
                                })
        except Exception as e:
            # 如果表格检测失败，返回空列表
            print(f"表格检测失败: {e}")
        
        return cells
