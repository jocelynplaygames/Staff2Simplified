"""
简谱图像渲染器
生成正规的简谱图像
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import List, Dict, Tuple, Optional
import os

class JianpuRenderer:
    """简谱图像渲染器"""
    
    def __init__(self, width: int = 1200, height: int = 800):
        """
        初始化渲染器
        Args:
            width: 图像宽度
            height: 图像高度
        """
        self.width = width
        self.height = height
        self.line_spacing = 40  # 简谱线间距
        self.note_spacing = 60  # 音符间距
        self.margin = 50  # 边距
        
        # 简谱符号映射
        self.jianpu_symbols = {
            '1': '1', '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
            '1#': '1♯', '2#': '2♯', '3#': '3♯', '4#': '4♯', '5#': '5♯', '6#': '6♯', '7#': '7♯',
            '1b': '1♭', '2b': '2♭', '3b': '3♭', '4b': '4♭', '5b': '5♭', '6b': '6♭', '7b': '7♭',
            '0': '0'  # 休止符
        }
        
        # 音符时值符号
        self.duration_symbols = {
            0.25: '♪',  # 十六分音符
            0.5: '♩',   # 八分音符
            1.0: '♩',   # 四分音符
            2.0: '𝅗𝅥',  # 二分音符
            4.0: '𝅝'    # 全音符
        }
    
    def create_jianpu_image(self, mapped_notes: List[Dict], title: str = "简谱") -> np.ndarray:
        """
        创建简谱图像
        Args:
            mapped_notes: 映射后的音符列表
            title: 标题
        Returns:
            简谱图像数组
        """
        # 创建空白图像
        image = np.ones((self.height, self.width, 3), dtype=np.uint8) * 255
        
        # 转换为PIL图像进行文字绘制
        pil_image = Image.fromarray(image)
        draw = ImageDraw.Draw(pil_image)
        
        # 尝试加载字体
        font_size = 24
        title_font_size = 32
        
        try:
            # 尝试使用系统字体
            font = ImageFont.truetype("arial.ttf", font_size)
            title_font = ImageFont.truetype("arial.ttf", title_font_size)
        except:
            try:
                # 尝试使用默认字体
                font = ImageFont.load_default()
                title_font = ImageFont.load_default()
            except:
                # 使用默认字体
                font = None
                title_font = None
        
        # 绘制标题
        title_x = self.width // 2
        title_y = 30
        if title_font:
            # 获取标题文本大小
            bbox = draw.textbbox((0, 0), title, font=title_font)
            title_width = bbox[2] - bbox[0]
            title_x = (self.width - title_width) // 2
        
        draw.text((title_x, title_y), title, fill=(0, 0, 0), font=title_font)
        
        # 绘制简谱线
        self._draw_jianpu_lines(draw, font)
        
        # 绘制音符
        self._draw_notes(draw, mapped_notes, font)
        
        # 绘制小节线
        self._draw_bar_lines(draw, mapped_notes)
        
        # 转换回OpenCV格式
        return np.array(pil_image)
    
    def _draw_jianpu_lines(self, draw: ImageDraw.Draw, font: Optional[ImageFont.FreeTypeFont]):
        """绘制简谱线"""
        start_x = self.margin
        end_x = self.width - self.margin
        start_y = 100
        
        # 绘制5条简谱线
        for i in range(5):
            y = start_y + i * self.line_spacing
            draw.line([(start_x, y), (end_x, y)], fill=(0, 0, 0), width=2)
        
        # 绘制高音点线（第6条线）
        y = start_y + 5 * self.line_spacing
        draw.line([(start_x, y), (end_x, y)], fill=(0, 0, 0), width=1)
    
    def _draw_notes(self, draw: ImageDraw.Draw, mapped_notes: List[Dict], font: Optional[ImageFont.FreeTypeFont]):
        """绘制音符"""
        if not mapped_notes:
            return
        
        start_x = self.margin + 100  # 留出空间给拍号
        start_y = 100
        current_x = start_x
        
        # 计算每小节的音符数（假设4/4拍）
        notes_per_bar = 4
        bar_width = self.note_spacing * notes_per_bar
        
        for i, note in enumerate(mapped_notes):
            jianpu = note['jianpu']
            
            # 计算音符位置
            bar_index = i // notes_per_bar
            note_in_bar = i % notes_per_bar
            x = start_x + bar_index * bar_width + note_in_bar * self.note_spacing
            
            # 计算音符在简谱线上的位置
            y = self._calculate_note_y_position(jianpu, start_y)
            
            # 绘制音符
            self._draw_single_note(draw, jianpu, x, y, font)
            
            # 绘制音符时值
            duration = note.get('duration', 1.0)
            self._draw_duration(draw, duration, x, y, font)
    
    def _calculate_note_y_position(self, jianpu: str, start_y: int) -> int:
        """计算音符在简谱线上的垂直位置"""
        # 简谱数字到位置的映射
        note_positions = {
            '1': 4, '2': 3, '3': 2, '4': 1, '5': 0, '6': -1, '7': -2,
            '1#': 4, '2#': 3, '3#': 2, '4#': 1, '5#': 0, '6#': -1, '7#': -2,
            '1b': 4, '2b': 3, '3b': 2, '4b': 1, '5b': 0, '6b': -1, '7b': -2,
            '0': 2  # 休止符位置
        }
        
        position = note_positions.get(jianpu, 2)
        return start_y + position * self.line_spacing // 2
    
    def _draw_single_note(self, draw: ImageDraw.Draw, jianpu: str, x: int, y: int, font: Optional[ImageFont.FreeTypeFont]):
        """绘制单个音符"""
        # 获取音符符号
        symbol = self.jianpu_symbols.get(jianpu, jianpu)
        
        if font:
            # 获取文本大小
            bbox = draw.textbbox((0, 0), symbol, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 居中绘制
            text_x = x - text_width // 2
            text_y = y - text_height // 2
            
            draw.text((text_x, text_y), symbol, fill=(0, 0, 0), font=font)
        else:
            # 使用简单绘制
            draw.text((x-5, y-5), symbol, fill=(0, 0, 0))
    
    def _draw_duration(self, draw: ImageDraw.Draw, duration: float, x: int, y: int, font: Optional[ImageFont.FreeTypeFont]):
        """绘制音符时值"""
        symbol = self.duration_symbols.get(duration, '♩')
        
        if font:
            # 在音符下方绘制时值
            bbox = draw.textbbox((0, 0), symbol, font=font)
            text_width = bbox[2] - bbox[0]
            
            text_x = x - text_width // 2
            text_y = y + 15
            
            draw.text((text_x, text_y), symbol, fill=(100, 100, 100), font=font)
    
    def _draw_bar_lines(self, draw: ImageDraw.Draw, mapped_notes: List[Dict]):
        """绘制小节线"""
        if not mapped_notes:
            return
        
        start_x = self.margin + 100
        start_y = 100
        end_y = start_y + 4 * self.line_spacing
        
        # 每4个音符画一条小节线
        notes_per_bar = 4
        bar_width = self.note_spacing * notes_per_bar
        
        for i in range(len(mapped_notes) // notes_per_bar + 1):
            x = start_x + i * bar_width
            draw.line([(x, start_y), (x, end_y)], fill=(0, 0, 0), width=3)
    
    def save_jianpu_image(self, mapped_notes: List[Dict], output_path: str, title: str = "简谱") -> None:
        """
        保存简谱图像
        Args:
            mapped_notes: 映射后的音符列表
            output_path: 输出文件路径
            title: 标题
        """
        try:
            # 生成简谱图像
            image = self.create_jianpu_image(mapped_notes, title)
            
            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            
            # 保存图像
            cv2.imwrite(output_path, image)
            print(f"简谱图像已保存到: {output_path}")
            
        except Exception as e:
            print(f"保存简谱图像失败: {str(e)}")
    
    def create_enhanced_jianpu_image(self, mapped_notes: List[Dict], title: str = "简谱") -> np.ndarray:
        """
        创建增强版简谱图像（包含更多音乐元素）
        Args:
            mapped_notes: 映射后的音符列表
            title: 标题
        Returns:
            增强版简谱图像
        """
        # 创建更大的图像
        width = 1600
        height = 1000
        
        # 创建空白图像
        image = np.ones((height, width, 3), dtype=np.uint8) * 255
        
        # 转换为PIL图像
        pil_image = Image.fromarray(image)
        draw = ImageDraw.Draw(pil_image)
        
        # 尝试加载字体
        try:
            font = ImageFont.truetype("arial.ttf", 28)
            title_font = ImageFont.truetype("arial.ttf", 36)
        except:
            font = ImageFont.load_default()
            title_font = ImageFont.load_default()
        
        # 绘制标题
        title_x = width // 2
        title_y = 40
        if title_font:
            bbox = draw.textbbox((0, 0), title, font=title_font)
            title_width = bbox[2] - bbox[0]
            title_x = (width - title_width) // 2
        
        draw.text((title_x, title_y), title, fill=(0, 0, 0), font=title_font)
        
        # 绘制拍号
        self._draw_time_signature(draw, "4/4", 80, 120, font)
        
        # 绘制调号
        self._draw_key_signature(draw, "C", 120, 120, font)
        
        # 绘制简谱线
        self._draw_enhanced_jianpu_lines(draw, font, width)
        
        # 绘制音符
        self._draw_enhanced_notes(draw, mapped_notes, font, width)
        
        return np.array(pil_image)
    
    def _draw_time_signature(self, draw: ImageDraw.Draw, time_sig: str, x: int, y: int, font: Optional[ImageFont.FreeTypeFont]):
        """绘制拍号"""
        if font:
            draw.text((x, y), time_sig, fill=(0, 0, 0), font=font)
    
    def _draw_key_signature(self, draw: ImageDraw.Draw, key: str, x: int, y: int, font: Optional[ImageFont.FreeTypeFont]):
        """绘制调号"""
        if font:
            draw.text((x, y), f"调号: {key}", fill=(0, 0, 0), font=font)
    
    def _draw_enhanced_jianpu_lines(self, draw: ImageDraw.Draw, font: Optional[ImageFont.FreeTypeFont], width: int):
        """绘制增强版简谱线"""
        start_x = 200
        end_x = width - 50
        start_y = 120
        
        # 绘制5条简谱线
        for i in range(5):
            y = start_y + i * 45
            draw.line([(start_x, y), (end_x, y)], fill=(0, 0, 0), width=2)
        
        # 绘制高音点线
        y = start_y + 5 * 45
        draw.line([(start_x, y), (end_x, y)], fill=(0, 0, 0), width=1)
    
    def _draw_enhanced_notes(self, draw: ImageDraw.Draw, mapped_notes: List[Dict], font: Optional[ImageFont.FreeTypeFont], width: int):
        """绘制增强版音符"""
        if not mapped_notes:
            return
        
        start_x = 200
        start_y = 120
        note_spacing = 80
        
        for i, note in enumerate(mapped_notes):
            jianpu = note['jianpu']
            x = start_x + i * note_spacing
            y = self._calculate_note_y_position(jianpu, start_y)
            
            # 绘制音符
            self._draw_single_note(draw, jianpu, x, y, font)
            
            # 绘制音符时值
            duration = note.get('duration', 1.0)
            self._draw_duration(draw, duration, x, y, font)
