"""
差异检测引擎
负责文本和图像差异检测
"""
import difflib
from PIL import Image
import numpy as np
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class TextDiff:
    """文本差异"""
    type: str  # 'add', 'delete', 'change'
    text1: str
    text2: str
    position: Optional[dict] = None  # bbox 位置


@dataclass
class VisualDiff:
    """视觉差异"""
    bbox: dict  # 差异区域
    intensity: float  # 差异强度 0-1


class DiffEngine:
    """差异检测引擎"""
    
    def __init__(self, threshold: float = 30):
        """
        初始化差异检测引擎
        
        Args:
            threshold: 像素差异阈值（0-255）
        """
        self.threshold = threshold
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        将文本按句子分割
        
        Args:
            text: 输入文本
            
        Returns:
            句子列表
        """
        import re
        # 按中英文标点分割句子
        # 包含：句号、问号、感叹号、分号、换行
        sentences = re.split(r'[。！？；\n.!?;]+', text)
        # 过滤空句子并去除首尾空白
        return [s.strip() for s in sentences if s.strip()]
    
    def _compare_sentences(self, text1: str, text2: str) -> List[dict]:
        """
        逐句比较两段文本
        
        Args:
            text1: 第一段文本
            text2: 第二段文本
            
        Returns:
            句子级差异列表
        """
        sentences1 = self._split_sentences(text1)
        sentences2 = self._split_sentences(text2)
        
        changes = []
        
        # 使用 SequenceMatcher 进行句子级对比
        matcher = difflib.SequenceMatcher(None, sentences1, sentences2)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                continue
            elif tag == 'delete':
                for i in range(i1, i2):
                    changes.append({
                        'type': 'delete',
                        'text': sentences1[i]
                    })
            elif tag == 'insert':
                for j in range(j1, j2):
                    changes.append({
                        'type': 'add',
                        'text': sentences2[j]
                    })
            elif tag == 'replace':
                # 对于替换，尝试找出具体哪些词变了
                for idx in range(max(i2 - i1, j2 - j1)):
                    old = sentences1[i1 + idx] if i1 + idx < i2 else ''
                    new = sentences2[j1 + idx] if j1 + idx < j2 else ''
                    if old and new:
                        changes.append({
                            'type': 'change',
                            'old': old,
                            'new': new
                        })
                    elif old:
                        changes.append({
                            'type': 'delete',
                            'text': old
                        })
                    else:
                        changes.append({
                            'type': 'add',
                            'text': new
                        })
        
        return changes
    
    def compare_text(self, text1: str, text2: str) -> List[TextDiff]:
        """
        比较两段文本的差异
        
        Args:
            text1: 第一段文本
            text2: 第二段文本
            
        Returns:
            差异列表
        """
        diffs = []
        
        # 按行分割
        lines1 = text1.splitlines()
        lines2 = text2.splitlines()
        
        # 使用 SequenceMatcher 进行比较
        matcher = difflib.SequenceMatcher(None, lines1, lines2)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                continue
            elif tag == 'delete':
                diffs.append(TextDiff(
                    type='delete',
                    text1='\n'.join(lines1[i1:i2]),
                    text2=''
                ))
            elif tag == 'insert':
                diffs.append(TextDiff(
                    type='add',
                    text1='',
                    text2='\n'.join(lines2[j1:j2])
                ))
            elif tag == 'replace':
                diffs.append(TextDiff(
                    type='change',
                    text1='\n'.join(lines1[i1:i2]),
                    text2='\n'.join(lines2[j1:j2])
                ))
        
        return diffs
    
    def compare_text_blocks(self, blocks1: List[dict], blocks2: List[dict]) -> List[TextDiff]:
        """
        比较两组文本块的差异（带位置信息）
        
        Args:
            blocks1: 第一个文档的文本块
            blocks2: 第二个文档的文本块
            
        Returns:
            差异列表
        """
        diffs = []
        
        # 用于标记已匹配的块
        matched_blocks2 = set()
        
        for block1 in blocks1:
            text1 = block1['text'].strip()
            bbox1 = block1['bbox']
            
            if not text1:
                continue
            
            # 在 blocks2 中查找最佳匹配
            best_match = None
            best_ratio = 0
            best_idx = -1
            
            for idx, block2 in enumerate(blocks2):
                if idx in matched_blocks2:
                    continue
                    
                text2 = block2['text'].strip()
                if not text2:
                    continue
                
                # 计算文本相似度
                ratio = difflib.SequenceMatcher(None, text1, text2).ratio()
                
                # 同时检查位置相似度
                bbox2 = block2['bbox']
                pos_similar = self._bbox_similar(bbox1, bbox2, tolerance=50)
                
                # 如果位置相似，提高匹配优先级
                if pos_similar and ratio > 0.5:
                    ratio += 0.3
                
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_match = block2
                    best_idx = idx
            
            if best_match and best_ratio > 0.6:
                # 找到匹配
                matched_blocks2.add(best_idx)
                text2 = best_match['text'].strip()
                
                # 如果文本不完全相同，标记为修改
                if text1 != text2:
                    diffs.append(TextDiff(
                        type='change',
                        text1=text1,
                        text2=text2,
                        position=best_match['bbox']
                    ))
            else:
                # 没有找到匹配，标记为删除
                diffs.append(TextDiff(
                    type='delete',
                    text1=text1,
                    text2='',
                    position=bbox1
                ))
        
        # 检查 blocks2 中未匹配的块（新增）
        for idx, block2 in enumerate(blocks2):
            if idx not in matched_blocks2:
                text2 = block2['text'].strip()
                if text2:
                    diffs.append(TextDiff(
                        type='add',
                        text1='',
                        text2=text2,
                        position=block2['bbox']
                    ))
        
        return diffs
    
    def compare_text_lines(self, lines1: List[dict], lines2: List[dict]) -> List[TextDiff]:
        """
        逐行比较文本差异
        
        Args:
            lines1: 第一个文档的行列表
            lines2: 第二个文档的行列表
            
        Returns:
            差异列表
        """
        diffs = []
        matched_lines2 = set()
        
        for line1 in lines1:
            text1 = line1['text'].strip()
            bbox1 = line1['bbox']
            
            if not text1:
                continue
            
            # 查找最佳匹配的行（基于位置相似性）
            best_match = None
            best_score = 0
            best_idx = -1
            
            for idx, line2 in enumerate(lines2):
                if idx in matched_lines2:
                    continue
                
                text2 = line2['text'].strip()
                bbox2 = line2['bbox']
                
                if not text2:
                    continue
                
                # 计算位置相似度（Y坐标接近度）
                y_diff = abs(bbox1['y0'] - bbox2['y0'])
                pos_score = 1.0 / (1.0 + y_diff / 10)  # Y坐标越接近分数越高
                
                # 计算文本相似度
                text_ratio = difflib.SequenceMatcher(None, text1, text2).ratio()
                
                # 综合评分
                score = pos_score * 0.4 + text_ratio * 0.6
                
                if score > best_score:
                    best_score = score
                    best_match = line2
                    best_idx = idx
            
            if best_match and best_score > 0.3:
                matched_lines2.add(best_idx)
                text2 = best_match['text'].strip()
                
                # 如果文本不同，记录为修改
                if text1 != text2:
                    diffs.append(TextDiff(
                        type='change',
                        text1=text1,
                        text2=text2,
                        position=best_match['bbox']
                    ))
            else:
                # 未匹配，记录为删除
                diffs.append(TextDiff(
                    type='delete',
                    text1=text1,
                    text2='',
                    position=bbox1
                ))
        
        # 检查未匹配的行（新增）
        for idx, line2 in enumerate(lines2):
            if idx not in matched_lines2:
                text2 = line2['text'].strip()
                if text2:
                    diffs.append(TextDiff(
                        type='add',
                        text1='',
                        text2=text2,
                        position=line2['bbox']
                    ))
        
        return diffs
    
    def compare_table_cells(self, cells1: List[dict], cells2: List[dict]) -> List[TextDiff]:
        """
        按表格单元格比较差异
        
        Args:
            cells1: 第一个文档的单元格列表
            cells2: 第二个文档的单元格列表
            
        Returns:
            差异列表
        """
        diffs = []
        
        # 创建单元格位置索引 (table_idx, row, col) -> cell
        cells1_by_pos = {(c['table_idx'], c['row'], c['col']): c for c in cells1}
        cells2_by_pos = {(c['table_idx'], c['row'], c['col']): c for c in cells2}
        
        all_positions = set(cells1_by_pos.keys()) | set(cells2_by_pos.keys())
        
        for pos in all_positions:
            cell1 = cells1_by_pos.get(pos)
            cell2 = cells2_by_pos.get(pos)
            
            if cell1 and cell2:
                # 两边都有单元格，比较内容
                text1 = cell1['text'].strip()
                text2 = cell2['text'].strip()
                
                if text1 != text2:
                    diffs.append(TextDiff(
                        type='change',
                        text1=text1,
                        text2=text2,
                        position=cell2['bbox']
                    ))
            elif cell1:
                # 只在第一个文档中有
                diffs.append(TextDiff(
                    type='delete',
                    text1=cell1['text'].strip(),
                    text2='',
                    position=cell1['bbox']
                ))
            else:
                # 只在第二个文档中有
                diffs.append(TextDiff(
                    type='add',
                    text1='',
                    text2=cell2['text'].strip(),
                    position=cell2['bbox']
                ))
        
        return diffs
    
    def _bbox_similar(self, bbox1: dict, bbox2: dict, tolerance: float = 5) -> bool:
        """检查两个边界框是否相似"""
        return (
            abs(bbox1['x0'] - bbox2['x0']) < tolerance and
            abs(bbox1['y0'] - bbox2['y0']) < tolerance and
            abs(bbox1['x1'] - bbox2['x1']) < tolerance and
            abs(bbox1['y1'] - bbox2['y1']) < tolerance
        )
    
    def compare_images(self, img1: Image.Image, img2: Image.Image) -> Tuple[Image.Image, List[VisualDiff]]:
        """
        比较两张图像的视觉差异
        
        Args:
            img1: 第一张图像
            img2: 第二张图像
            
        Returns:
            (差异图像, 差异区域列表)
        """
        # 确保图像大小一致
        if img1.size != img2.size:
            # 调整到相同大小
            max_width = max(img1.width, img2.width)
            max_height = max(img1.height, img2.height)
            
            new_img1 = Image.new('RGB', (max_width, max_height), 'white')
            new_img1.paste(img1, (0, 0))
            img1 = new_img1
            
            new_img2 = Image.new('RGB', (max_width, max_height), 'white')
            new_img2.paste(img2, (0, 0))
            img2 = new_img2
        
        # 转换为 numpy 数组
        arr1 = np.array(img1.convert('RGB')).astype(np.float32)
        arr2 = np.array(img2.convert('RGB')).astype(np.float32)
        
        # 计算差异
        diff = np.abs(arr1 - arr2)
        diff_gray = np.mean(diff, axis=2)
        
        # 创建差异掩码
        mask = diff_gray > self.threshold
        
        # 找出差异区域
        diff_regions = self._find_diff_regions(mask)
        
        # 创建差异可视化图像
        diff_img = self._create_diff_image(img1, img2, mask)
        
        return diff_img, diff_regions
    
    def _find_diff_regions(self, mask: np.ndarray, min_area: int = 100) -> List[VisualDiff]:
        """
        找出差异区域
        
        Args:
            mask: 差异掩码
            min_area: 最小区域面积
            
        Returns:
            差异区域列表
        """
        regions = []
        
        # 简单的连通区域检测
        # 将掩码分块处理
        block_size = 50
        h, w = mask.shape
        
        for y in range(0, h, block_size):
            for x in range(0, w, block_size):
                y_end = min(y + block_size, h)
                x_end = min(x + block_size, w)
                
                block = mask[y:y_end, x:x_end]
                diff_count = np.sum(block)
                
                if diff_count > min_area:
                    intensity = diff_count / block.size
                    regions.append(VisualDiff(
                        bbox={
                            'x0': x,
                            'y0': y,
                            'x1': x_end,
                            'y1': y_end
                        },
                        intensity=float(intensity)
                    ))
        
        # 合并相邻区域
        regions = self._merge_regions(regions)
        
        return regions
    
    def _merge_regions(self, regions: List[VisualDiff], margin: int = 10) -> List[VisualDiff]:
        """合并相邻的差异区域"""
        if not regions:
            return []
        
        # 按位置排序
        sorted_regions = sorted(regions, key=lambda r: (r.bbox['y0'], r.bbox['x0']))
        
        merged = [sorted_regions[0]]
        
        for region in sorted_regions[1:]:
            last = merged[-1]
            
            # 检查是否可以合并
            if (region.bbox['x0'] <= last.bbox['x1'] + margin and
                region.bbox['y0'] <= last.bbox['y1'] + margin):
                # 合并
                merged[-1] = VisualDiff(
                    bbox={
                        'x0': min(last.bbox['x0'], region.bbox['x0']),
                        'y0': min(last.bbox['y0'], region.bbox['y0']),
                        'x1': max(last.bbox['x1'], region.bbox['x1']),
                        'y1': max(last.bbox['y1'], region.bbox['y1'])
                    },
                    intensity=max(last.intensity, region.intensity)
                )
            else:
                merged.append(region)
        
        return merged
    
    def _create_diff_image(self, img1: Image.Image, img2: Image.Image, 
                           mask: np.ndarray) -> Image.Image:
        """
        创建差异可视化图像
        
        Args:
            img1: 第一张图像
            img2: 第二张图像
            mask: 差异掩码
            
        Returns:
            差异可视化图像
        """
        # 创建混合图像
        arr1 = np.array(img1.convert('RGB'))
        arr2 = np.array(img2.convert('RGB'))
        
        # 基础：两张图像的平均
        result = ((arr1.astype(np.float32) + arr2.astype(np.float32)) / 2).astype(np.uint8)
        
        # 在差异区域添加红色高亮
        mask_3d = np.stack([mask] * 3, axis=2)
        highlight = np.zeros_like(result)
        highlight[:, :, 0] = 255  # 红色通道
        
        # 混合高亮
        alpha = 0.3
        result = np.where(
            mask_3d,
            (result * (1 - alpha) + highlight * alpha).astype(np.uint8),
            result
        )
        
        return Image.fromarray(result)
