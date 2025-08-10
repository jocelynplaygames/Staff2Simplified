"""
音高映射模块
将五线谱位置转换为音高
"""

import sys
import os
from typing import List, Dict

# 添加utils目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from music_utils import MusicUtils

class PitchMapper:
    """音高映射器类"""
    
    def __init__(self):
        self.music_utils = MusicUtils()
    
    def map_notes_to_pitch(self, note_info: List[Dict], clef: str = 'treble') -> List[Dict]:
        """
        将音符信息映射为音高
        Args:
            note_info: 音符信息列表
            clef: 谱号类型 ('treble' 或 'bass')
        Returns:
            包含音高的音符列表
        """
        mapped_notes = []
        
        for note in note_info:
            line_position = note['position']
            
            # 将五线谱位置转换为音高
            pitch = self.music_utils.staff_line_to_pitch(line_position, clef)
            
            # 转换为简谱
            jianpu = self.music_utils.pitch_to_jianpu(pitch)
            
            mapped_note = {
                'original_position': line_position,
                'pitch': pitch,
                'jianpu': jianpu,
                'x': note['x'],
                'y': note['y'],
                'clef_type': clef  # 保留谱号类型信息
            }
            
            mapped_notes.append(mapped_note)
        
        return mapped_notes
    
    def detect_clef_from_image(self, image_data: Dict) -> str:
        """
        从图像数据检测谱号类型
        Args:
            image_data: 图像处理结果
        Returns:
            谱号类型
        """
        # 这里可以添加更复杂的谱号检测逻辑
        # 暂时返回默认的高音谱号
        return 'treble'
    
    def process_notes(self, image_processor_results: Dict) -> List[Dict]:
        """
        处理音符数据
        Args:
            image_processor_results: 图像处理结果
        Returns:
            处理后的音符列表
        """
        if not image_processor_results['success']:
            return []
        
        # 获取音符信息
        note_info = image_processor_results['note_positions']
        
        # 检测谱号
        clef = self.detect_clef_from_image(image_processor_results)
        print(f"检测到谱号类型: {clef}")
        
        # 映射音高
        mapped_notes = self.map_notes_to_pitch(note_info, clef)
        
        print(f"成功映射 {len(mapped_notes)} 个音符")
        
        return mapped_notes
    
    def get_note_sequence(self, mapped_notes: List[Dict]) -> List[str]:
        """
        获取音符序列
        Args:
            mapped_notes: 映射后的音符列表
        Returns:
            简谱音符序列
        """
        return [note['jianpu'] for note in mapped_notes]
    
    def format_notes_for_output(self, mapped_notes: List[Dict]) -> str:
        """
        格式化音符输出
        Args:
            mapped_notes: 映射后的音符列表
        Returns:
            格式化的输出字符串
        """
        if not mapped_notes:
            return "未检测到音符"
        
        output_lines = []
        output_lines.append("检测到的音符:")
        output_lines.append("=" * 50)
        
        for i, note in enumerate(mapped_notes, 1):
            line = f"{i:2d}. 位置: {note['original_position']:5.1f} | "
            line += f"音高: {note['pitch']:3s} | "
            line += f"简谱: {note['jianpu']:3s}"
            output_lines.append(line)
        
        output_lines.append("=" * 50)
        
        # 添加简谱序列
        sequence = self.get_note_sequence(mapped_notes)
        output_lines.append(f"简谱序列: {' '.join(sequence)}")
        
        return '\n'.join(output_lines) 