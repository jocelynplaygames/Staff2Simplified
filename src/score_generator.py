"""
简谱生成模块
生成最终的简谱输出
"""

import sys
import os
from typing import List, Dict
from datetime import datetime

# 添加utils目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'utils'))
from music_utils import MusicUtils
from jianpu_renderer import JianpuRenderer

class ScoreGenerator:
    """简谱生成器类"""
    
    def __init__(self):
        self.music_utils = MusicUtils()
        self.jianpu_renderer = JianpuRenderer()
    
    def generate_jianpu_score(self, mapped_notes: List[Dict], title: str = "简谱") -> str:
        """
        生成简谱
        Args:
            mapped_notes: 映射后的音符列表
            title: 标题
        Returns:
            简谱字符串
        """
        if not mapped_notes:
            return "未检测到音符，无法生成简谱"
        
        # 分离高低音谱号的音符
        treble_notes = [note for note in mapped_notes if note.get('clef_type') == 'treble']
        bass_notes = [note for note in mapped_notes if note.get('clef_type') == 'bass']
        
        output_lines = []
        output_lines.append(f"{title}")
        output_lines.append("=" * 60)
        output_lines.append("")
        
        # 高音谱号部分
        if treble_notes:
            output_lines.append("🎼 高音谱号 (右手):")
            output_lines.append("-" * 30)
            treble_sequence = [note['jianpu'] for note in treble_notes]
            output_lines.append(" ".join(treble_sequence))
            output_lines.append("")
        
        # 低音谱号部分
        if bass_notes:
            output_lines.append("🎼 低音谱号 (左手):")
            output_lines.append("-" * 30)
            bass_sequence = [note['jianpu'] for note in bass_notes]
            output_lines.append(" ".join(bass_sequence))
            output_lines.append("")
        
        # 合并的简谱（按时间顺序）
        output_lines.append("🎵 完整简谱 (按时间顺序):")
        output_lines.append("-" * 30)
        all_sequence = [note['jianpu'] for note in mapped_notes]
        output_lines.append(" ".join(all_sequence))
        output_lines.append("")
        
        # 统计信息
        output_lines.append("📊 统计信息:")
        output_lines.append("-" * 30)
        output_lines.append(f"总音符数: {len(mapped_notes)}")
        output_lines.append(f"高音谱号音符: {len(treble_notes)}")
        output_lines.append(f"低音谱号音符: {len(bass_notes)}")
        output_lines.append("")
        output_lines.append("=" * 60)
        
        return '\n'.join(output_lines)
    
    def generate_detailed_score(self, mapped_notes: List[Dict], title: str = "详细简谱") -> str:
        """
        生成详细简谱（包含更多信息）
        Args:
            mapped_notes: 映射后的音符列表
            title: 标题
        Returns:
            详细简谱字符串
        """
        if not mapped_notes:
            return "未检测到音符，无法生成简谱"
        
        output_lines = []
        output_lines.append(f"{title}")
        output_lines.append("=" * 60)
        output_lines.append("")
        
        # 添加统计信息
        output_lines.append(f"音符总数: {len(mapped_notes)}")
        output_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output_lines.append("")
        
        # 添加音符详细信息
        output_lines.append("音符详细信息:")
        output_lines.append("-" * 60)
        
        for i, note in enumerate(mapped_notes, 1):
            line = f"{i:3d}. 位置: {note['original_position']:6.1f} | "
            line += f"坐标: ({note['x']:4d}, {note['y']:4d}) | "
            line += f"音高: {note['pitch']:3s} | "
            line += f"简谱: {note['jianpu']:3s}"
            output_lines.append(line)
        
        output_lines.append("")
        output_lines.append("简谱序列:")
        output_lines.append("-" * 60)
        
        # 生成简谱序列
        sequence = [note['jianpu'] for note in mapped_notes]
        output_lines.append(" ".join(sequence))
        
        output_lines.append("")
        output_lines.append("=" * 60)
        
        return '\n'.join(output_lines)
    
    def save_score_to_file(self, score_text: str, output_path: str) -> None:
        """
        保存简谱到文件
        Args:
            score_text: 简谱文本
            output_path: 输出文件路径
        """
        try:
            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            
            # 保存文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(score_text)
            
            print(f"简谱已保存到: {output_path}")
            
        except Exception as e:
            print(f"保存简谱失败: {str(e)}")
    
    def generate_music_xml(self, mapped_notes: List[Dict], output_path: str) -> None:
        """
        生成MusicXML格式文件（可选功能）
        Args:
            mapped_notes: 映射后的音符列表
            output_path: 输出文件路径
        """
        try:
            # 这里可以添加MusicXML生成逻辑
            # 暂时生成简单的XML格式
            xml_content = self._create_simple_music_xml(mapped_notes)
            
            # 保存文件
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(xml_content)
            
            print(f"MusicXML文件已保存到: {output_path}")
            
        except Exception as e:
            print(f"生成MusicXML失败: {str(e)}")
    
    def _create_simple_music_xml(self, mapped_notes: List[Dict]) -> str:
        """
        创建简单的MusicXML内容
        Args:
            mapped_notes: 映射后的音符列表
        Returns:
            XML字符串
        """
        xml_lines = []
        xml_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
        xml_lines.append('<music>')
        xml_lines.append('  <score>')
        xml_lines.append('    <notes>')
        
        for note in mapped_notes:
            xml_lines.append(f'      <note pitch="{note["pitch"]}" jianpu="{note["jianpu"]}" />')
        
        xml_lines.append('    </notes>')
        xml_lines.append('  </score>')
        xml_lines.append('</music>')
        
        return '\n'.join(xml_lines)
    
    def generate_summary_report(self, mapped_notes: List[Dict], 
                              processing_time: float = 0.0) -> str:
        """
        生成处理报告
        Args:
            mapped_notes: 映射后的音符列表
            processing_time: 处理时间（秒）
        Returns:
            报告字符串
        """
        report_lines = []
        report_lines.append("五线谱转简谱处理报告")
        report_lines.append("=" * 50)
        report_lines.append("")
        
        # 基本信息
        report_lines.append(f"处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"处理耗时: {processing_time:.2f} 秒")
        report_lines.append(f"检测音符数: {len(mapped_notes)}")
        report_lines.append("")
        
        # 音符统计
        if mapped_notes:
            pitches = [note['pitch'] for note in mapped_notes]
            unique_pitches = list(set(pitches))
            report_lines.append(f"不同音高数: {len(unique_pitches)}")
            report_lines.append(f"音高范围: {min(pitches)} - {max(pitches)}")
            report_lines.append("")
        
        # 简谱预览
        if mapped_notes:
            sequence = [note['jianpu'] for note in mapped_notes]
            preview = " ".join(sequence[:20])  # 只显示前20个音符
            if len(sequence) > 20:
                preview += " ..."
            report_lines.append(f"简谱预览: {preview}")
        
        report_lines.append("")
        report_lines.append("=" * 50)
        
        return '\n'.join(report_lines)
    
    def generate_jianpu_image(self, mapped_notes: List[Dict], output_path: str, title: str = "简谱") -> None:
        """
        生成简谱图像
        Args:
            mapped_notes: 映射后的音符列表
            output_path: 输出图像路径
            title: 标题
        """
        try:
            self.jianpu_renderer.save_jianpu_image(mapped_notes, output_path, title)
        except Exception as e:
            print(f"生成简谱图像失败: {str(e)}")
    
    def generate_enhanced_jianpu_image(self, mapped_notes: List[Dict], output_path: str, title: str = "简谱") -> None:
        """
        生成增强版简谱图像
        Args:
            mapped_notes: 映射后的音符列表
            output_path: 输出图像路径
            title: 标题
        """
        try:
            # 生成增强版简谱图像
            image = self.jianpu_renderer.create_enhanced_jianpu_image(mapped_notes, title)
            
            # 确保输出目录存在
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            
            # 保存图像
            import cv2
            cv2.imwrite(output_path, image)
            print(f"增强版简谱图像已保存到: {output_path}")
            
        except Exception as e:
            print(f"生成增强版简谱图像失败: {str(e)}") 