"""
图像处理模块
整合图像预处理和五线谱检测功能
"""

import cv2
import numpy as np
from typing import List, Dict, Tuple
import sys
import os

# 添加utils目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from image_utils import ImageUtils

class ImageProcessor:
    """图像处理器类"""
    
    def __init__(self):
        self.image_utils = ImageUtils()
    
    def process_image(self, image_path: str) -> Dict:
        """
        处理五线谱图像
        Args:
            image_path: 图像路径
        Returns:
            处理结果字典
        """
        try:
            # 加载图像
            print("正在加载图像...")
            image = self.image_utils.load_image(image_path)
            
            # 调整图像大小
            image = self.image_utils.resize_image(image, target_width=1200)
            
            # 增强对比度
            enhanced = self.image_utils.enhance_image_contrast(image)
            
            # 预处理图像
            print("正在预处理图像...")
            processed = self.image_utils.preprocess_image(enhanced)
            
            # 检测五线谱线条
            print("正在检测五线谱线条...")
            staff_lines = self.image_utils.detect_staff_lines(processed)
            
            if len(staff_lines) < 5:
                print("警告: 检测到的五线谱线条不足5条")
            
            # 提取五线谱区域
            staff_region = self.image_utils.extract_staff_region(processed, staff_lines)
            
            # 检测音符位置
            print("正在检测音符位置...")
            note_positions = self.image_utils.detect_note_positions(staff_region, staff_lines)
            
            # 计算音符在五线谱中的位置
            note_line_positions = []
            for x, y in note_positions:
                line_pos = self.image_utils.calculate_note_line_position(y, staff_lines)
                note_line_positions.append({
                    'x': x,
                    'y': y,
                    'line_position': line_pos
                })
            
            # 按x坐标排序（从左到右）
            note_line_positions.sort(key=lambda x: x['x'])
            
            # 绘制检测结果
            result_image = self.image_utils.draw_detection_results(
                enhanced, staff_lines, note_positions
            )
            
            return {
                'success': True,
                'original_image': image,
                'processed_image': processed,
                'result_image': result_image,
                'staff_lines': staff_lines,
                'note_positions': note_line_positions,
                'staff_region': staff_region
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def save_results(self, results: Dict, output_dir: str) -> None:
        """
        保存处理结果
        Args:
            results: 处理结果
            output_dir: 输出目录
        """
        if not results['success']:
            print(f"处理失败: {results['error']}")
            return
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存结果图像
        result_path = os.path.join(output_dir, 'detection_result.png')
        self.image_utils.save_image(results['result_image'], result_path)
        print(f"检测结果已保存到: {result_path}")
        
        # 保存处理后的图像
        processed_path = os.path.join(output_dir, 'processed_image.png')
        self.image_utils.save_image(results['processed_image'], processed_path)
        print(f"处理后图像已保存到: {processed_path}")
    
    def get_note_info(self, results: Dict) -> List[Dict]:
        """
        获取音符信息
        Args:
            results: 处理结果
        Returns:
            音符信息列表
        """
        if not results['success']:
            return []
        
        notes = []
        for note in results['note_positions']:
            notes.append({
                'position': note['line_position'],
                'x': note['x'],
                'y': note['y']
            })
        
        return notes 