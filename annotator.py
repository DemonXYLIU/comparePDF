"""
标注生成器
负责在 PDF 页面图像上添加差异标注
"""
from PIL import Image, ImageDraw, ImageFont
from typing import List, Tuple, Optional
import os


class Colors:
    """颜色定义"""
    DELETE = (255, 100, 100, 77)    # 红色透明 (删除)
    ADD = (100, 255, 100, 77)       # 绿色透明 (新增)
    CHANGE = (255, 255, 100, 77)    # 黄色透明 (修改)
    
    DELETE_BORDER = (255, 50, 50, 255)
    ADD_BORDER = (50, 200, 50, 255)
    CHANGE_BORDER = (255, 180, 50, 255)
    
    # 描边颜色（更鲜艳）
    DELETE_STROKE = (220, 50, 50)
    ADD_STROKE = (50, 180, 50)
    CHANGE_STROKE = (230, 150, 30)
    
    TEXT_BG = (0, 0, 0, 180)
    TEXT_FG = (255, 255, 255)
    
    # 高亮选中色
    HIGHLIGHT = (99, 102, 241, 100)  # 紫色透明
    HIGHLIGHT_BORDER = (99, 102, 241, 255)


class Annotator:
    """标注生成器"""
    
    def __init__(self, dpi: int = 150):
        """
        初始化标注生成器
        
        Args:
            dpi: 图像 DPI（用于坐标转换）
        """
        self.dpi = dpi
        self.scale = dpi / 72  # PDF 点到像素的缩放比例
        
        # 尝试加载中文字体
        self.font = self._load_font()
    
    def _load_font(self, size: int = 12) -> ImageFont.FreeTypeFont:
        """加载字体"""
        # 常见的中文字体路径
        font_paths = [
            "/System/Library/Fonts/PingFang.ttc",  # macOS
            "/System/Library/Fonts/STHeiti Light.ttc",  # macOS
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",  # Linux
            "C:\\Windows\\Fonts\\msyh.ttc",  # Windows
        ]
        
        for path in font_paths:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except:
                    continue
        
        # 回退到默认字体
        try:
            return ImageFont.truetype("arial.ttf", size)
        except:
            return ImageFont.load_default()
    
    def annotate_differences(self, 
                            img: Image.Image, 
                            text_diffs: List[dict],
                            visual_diffs: List[dict],
                            side: str = 'left',
                            use_stroke: bool = False) -> Image.Image:
        """
        在图像上标注差异
        
        Args:
            img: 原始图像
            text_diffs: 文本差异列表
            visual_diffs: 视觉差异列表
            side: 'left' 或 'right'，决定显示哪些差异
            use_stroke: 是否使用描边模式（而不是填充色块）
            
        Returns:
            标注后的图像
        """
        # 创建 RGBA 图像以支持透明度
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # 创建标注层
        overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        
        # 标注文本差异
        for diff in text_diffs:
            if diff.get('position'):
                self._draw_text_diff(draw, diff, side, use_stroke)
        
        # 标注视觉差异（不使用描边模式）
        if not use_stroke:
            for diff in visual_diffs:
                self._draw_visual_diff(draw, diff)
        
        # 合并图像
        result = Image.alpha_composite(img, overlay)
        
        return result
    
    def _draw_text_diff(self, draw: ImageDraw.Draw, diff: dict, side: str, use_stroke: bool = False):
        """绘制文本差异标注"""
        pos = diff['position']
        diff_type = diff['type']
        
        # 转换坐标到像素
        x0 = int(pos['x0'] * self.scale)
        y0 = int(pos['y0'] * self.scale)
        x1 = int(pos['x1'] * self.scale)
        y1 = int(pos['y1'] * self.scale)
        
        # 确保坐标有效（x1 >= x0, y1 >= y0）
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        
        # 确保最小尺寸
        if x1 - x0 < 5:
            x1 = x0 + 5
        if y1 - y0 < 5:
            y1 = y0 + 5
        
        # 选择颜色
        if diff_type == 'delete':
            # 删除只在左边或merged模式显示
            if side == 'right':
                return
            fill_color = Colors.DELETE
            border_color = Colors.DELETE_BORDER
            stroke_color = Colors.DELETE_STROKE
            label = "删除"
        elif diff_type == 'add':
            # 新增只在右边或merged模式显示
            if side == 'left':
                return
            fill_color = Colors.ADD
            border_color = Colors.ADD_BORDER
            stroke_color = Colors.ADD_STROKE
            label = "新增"
        else:  # change
            fill_color = Colors.CHANGE
            border_color = Colors.CHANGE_BORDER
            stroke_color = Colors.CHANGE_STROKE
            label = "修改"
        
        # 文本差异始终使用描边模式（不填充色块）
        stroke_width = 2
        draw.rectangle([x0, y0, x1, y1], outline=stroke_color + (255,), width=stroke_width)
        
        # 绘制标签
        label_y = y0 - 20 if y0 > 25 else y1 + 5
        self._draw_label(draw, label, x0, label_y)
    
    def _draw_visual_diff(self, draw: ImageDraw.Draw, diff: dict):
        """绘制视觉差异标注"""
        bbox = diff['bbox']
        intensity = diff.get('intensity', 0.5)
        
        x0 = int(bbox['x0'])
        y0 = int(bbox['y0'])
        x1 = int(bbox['x1'])
        y1 = int(bbox['y1'])
        
        # 根据强度调整透明度
        alpha = int(50 + intensity * 100)
        fill_color = (255, 200, 100, alpha)
        border_color = (255, 150, 50, 200)
        
        draw.rectangle([x0, y0, x1, y1], fill=fill_color, outline=border_color, width=2)
    
    def _draw_label(self, draw: ImageDraw.Draw, text: str, x: int, y: int):
        """绘制标签"""
        # 计算文本大小
        bbox = draw.textbbox((x, y), text, font=self.font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # 绘制背景
        padding = 3
        draw.rectangle(
            [x - padding, y - padding, x + text_width + padding, y + text_height + padding],
            fill=Colors.TEXT_BG
        )
        
        # 绘制文本
        draw.text((x, y), text, fill=Colors.TEXT_FG, font=self.font)
    
    def create_side_by_side(self, 
                           img_left: Image.Image, 
                           img_right: Image.Image,
                           gap: int = 20) -> Image.Image:
        """
        创建左右并排对比图像
        
        Args:
            img_left: 左边图像
            img_right: 右边图像
            gap: 两图之间的间隔
            
        Returns:
            合并后的图像
        """
        width = img_left.width + gap + img_right.width
        height = max(img_left.height, img_right.height)
        
        result = Image.new('RGB', (width, height), 'white')
        result.paste(img_left.convert('RGB'), (0, 0))
        result.paste(img_right.convert('RGB'), (img_left.width + gap, 0))
        
        # 在中间画分隔线
        draw = ImageDraw.Draw(result)
        x = img_left.width + gap // 2
        draw.line([(x, 0), (x, height)], fill=(200, 200, 200), width=2)
        
        return result
    
    def create_merged_view(self,
                          img_left: Image.Image,
                          img_right: Image.Image,
                          text_diffs: List[dict] = None,
                          visual_diffs: List[dict] = None,
                          alpha: float = 0.5) -> Image.Image:
        """
        创建合并重叠对比图像，并标注差异
        
        Args:
            img_left: 左边图像
            img_right: 右边图像
            text_diffs: 文本差异列表
            visual_diffs: 视觉差异列表
            alpha: 混合比例
            
        Returns:
            合并后的图像
        """
        # 确保图像大小一致
        width = max(img_left.width, img_right.width)
        height = max(img_left.height, img_right.height)
        
        # 创建统一大小的图像
        left = Image.new('RGBA', (width, height), (255, 255, 255, 255))
        right = Image.new('RGBA', (width, height), (255, 255, 255, 255))
        
        left.paste(img_left.convert('RGBA'), (0, 0))
        right.paste(img_right.convert('RGBA'), (0, 0))
        
        # 混合图像
        result = Image.blend(left, right, alpha)
        
        # 在合并图像上添加差异标注
        if text_diffs:
            # 创建标注层
            overlay = Image.new('RGBA', result.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            
            for diff in text_diffs:
                pos = diff.get('position')
                if not pos:
                    continue
                    
                diff_type = diff.get('type', 'change')
                
                # 转换坐标到像素
                x0 = int(pos['x0'] * self.scale)
                y0 = int(pos['y0'] * self.scale)
                x1 = int(pos['x1'] * self.scale)
                y1 = int(pos['y1'] * self.scale)
                
                # 确保坐标有效
                if x1 < x0:
                    x0, x1 = x1, x0
                if y1 < y0:
                    y0, y1 = y1, y0
                if x1 - x0 < 5:
                    x1 = x0 + 5
                if y1 - y0 < 5:
                    y1 = y0 + 5
                
                # 选择颜色
                if diff_type == 'delete':
                    stroke_color = Colors.DELETE_STROKE
                    label = "删除"
                elif diff_type == 'add':
                    stroke_color = Colors.ADD_STROKE
                    label = "新增"
                else:
                    stroke_color = Colors.CHANGE_STROKE
                    label = "修改"
                
                # 绘制描边框
                draw.rectangle([x0, y0, x1, y1], outline=stroke_color + (255,), width=2)
                
                # 绘制标签
                label_y = y0 - 20 if y0 > 25 else y1 + 5
                self._draw_label(draw, label, x0, label_y)
            
            # 合并标注层
            result = Image.alpha_composite(result, overlay)
        
        # 标注视觉差异（用橙色色块）
        if visual_diffs:
            overlay2 = Image.new('RGBA', result.size, (0, 0, 0, 0))
            draw2 = ImageDraw.Draw(overlay2)
            
            for diff in visual_diffs:
                bbox = diff.get('bbox')
                if not bbox:
                    continue
                
                x0 = int(bbox['x0'])
                y0 = int(bbox['y0'])
                x1 = int(bbox['x1'])
                y1 = int(bbox['y1'])
                
                # 确保坐标有效
                if x1 < x0:
                    x0, x1 = x1, x0
                if y1 < y0:
                    y0, y1 = y1, y0
                
                # 绘制橙色半透明色块
                fill_color = (255, 150, 50, 60)  # 橙色半透明
                border_color = (255, 120, 20, 200)
                draw2.rectangle([x0, y0, x1, y1], fill=fill_color, outline=border_color, width=2)
            
            result = Image.alpha_composite(result, overlay2)
        
        return result.convert('RGB')
    
    def create_diff_overlay(self,
                           img_base: Image.Image,
                           diff_mask: Image.Image) -> Image.Image:
        """
        创建差异叠加视图
        
        Args:
            img_base: 基础图像
            diff_mask: 差异掩码图像
            
        Returns:
            叠加后的图像
        """
        if img_base.mode != 'RGBA':
            img_base = img_base.convert('RGBA')
        
        if diff_mask.mode != 'RGBA':
            diff_mask = diff_mask.convert('RGBA')
        
        # 确保大小一致
        if img_base.size != diff_mask.size:
            diff_mask = diff_mask.resize(img_base.size, Image.Resampling.LANCZOS)
        
        return Image.alpha_composite(img_base, diff_mask)
