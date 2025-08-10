"""
音乐工具函数模块
包含音高映射、简谱转换等核心功能
"""

import numpy as np
from typing import List, Dict, Tuple

class MusicUtils:
    """音乐工具类"""
    
    # 五线谱音高映射表 (从低音到高音)
    STAFF_PITCH_MAP = {
        # 低音谱号 (F谱号)
        'bass': {
            'lines': ['G2', 'B2', 'D3', 'F3', 'A3'],  # 从下到上
            'spaces': ['A2', 'C3', 'E3', 'G3']        # 从下到上
        },
        # 高音谱号 (G谱号)
        'treble': {
            'lines': ['E4', 'G4', 'B4', 'D5', 'F5'],  # 从下到上
            'spaces': ['F4', 'A4', 'C5', 'E5']        # 从下到上
        }
    }
    
    # 简谱音高映射
    JIANPU_MAP = {
        'C': '1', 'C#': '1#', 'Db': '1b',
        'D': '2', 'D#': '2#', 'Eb': '2b',
        'E': '3', 'E#': '3#', 'Fb': '3b',
        'F': '4', 'F#': '4#', 'Gb': '4b',
        'G': '5', 'G#': '5#', 'Ab': '5b',
        'A': '6', 'A#': '6#', 'Bb': '6b',
        'B': '7', 'B#': '7#', 'Cb': '7b'
    }
    
    # 音符时值映射
    NOTE_DURATION_MAP = {
        'whole': 4,      # 全音符
        'half': 2,       # 二分音符
        'quarter': 1,    # 四分音符
        'eighth': 0.5,   # 八分音符
        'sixteenth': 0.25  # 十六分音符
    }
    
    @staticmethod
    def detect_clef(image: np.ndarray) -> str:
        """
        检测谱号类型
        Args:
            image: 五线谱图像
        Returns:
            'treble' 或 'bass'
        """
        # 这里可以添加更复杂的谱号检测逻辑
        # 暂时返回默认的高音谱号
        return 'treble'
    
    @staticmethod
    def staff_line_to_pitch(line_position: int, clef: str = 'treble') -> str:
        """
        将五线谱位置转换为音高
        Args:
            line_position: 五线谱中的位置 (0为最下一条线)
            clef: 谱号类型
        Returns:
            音高字符串 (如 'C4', 'D5')
        """
        if clef not in MusicUtils.STAFF_PITCH_MAP:
            clef = 'treble'
            
        pitch_map = MusicUtils.STAFF_PITCH_MAP[clef]
        
        # 计算相对位置
        if line_position < 0:
            # 低于五线谱的音符
            return f"C{3 + line_position // 2}"
        elif line_position < 5:
            # 五线谱内的音符
            return pitch_map['lines'][line_position]
        elif line_position < 9:
            # 五线谱间的音符
            return pitch_map['spaces'][line_position - 5]
        else:
            # 高于五线谱的音符
            return f"C{5 + (line_position - 9) // 2}"
    
    @staticmethod
    def pitch_to_jianpu(pitch: str) -> str:
        """
        将音高转换为简谱
        Args:
            pitch: 音高字符串 (如 'C4', 'D5')
        Returns:
            简谱字符串 (如 '1', '2')
        """
        # 提取音名
        note_name = ''
        for char in pitch:
            if char.isalpha():
                note_name += char
            else:
                break
        
        # 获取简谱表示
        jianpu = MusicUtils.JIANPU_MAP.get(note_name, '1')
        
        # 添加八度信息
        octave = 0
        for char in pitch:
            if char.isdigit():
                octave = int(char)
                break
        
        # 根据八度添加点号
        if octave > 4:
            jianpu += "'" * (octave - 4)  # 高八度
        elif octave < 4:
            jianpu += "." * (4 - octave)  # 低八度
            
        return jianpu
    
    @staticmethod
    def detect_note_duration(note_image: np.ndarray) -> float:
        """
        检测音符时值
        Args:
            note_image: 音符图像
        Returns:
            时值 (以四分音符为1)
        """
        # 这里可以添加更复杂的时值检测逻辑
        # 暂时返回默认的四分音符
        return 1.0
    
    @staticmethod
    def generate_jianpu_score(notes: List[Dict]) -> str:
        """
        生成简谱字符串
        Args:
            notes: 音符列表，每个音符包含音高和时值
        Returns:
            简谱字符串
        """
        score = []
        
        for note in notes:
            pitch = note.get('pitch', 'C4')
            duration = note.get('duration', 1.0)
            
            # 转换为简谱
            jianpu = MusicUtils.pitch_to_jianpu(pitch)
            
            # 添加时值信息
            if duration == 0.5:
                jianpu += "-"  # 八分音符
            elif duration == 0.25:
                jianpu += "--"  # 十六分音符
            elif duration == 2:
                jianpu += "---"  # 二分音符
            elif duration == 4:
                jianpu += "----"  # 全音符
            
            score.append(jianpu)
        
        return " ".join(score)
    
    @staticmethod
    def format_jianpu_output(notes: List[Dict], title: str = "简谱") -> str:
        """
        格式化简谱输出
        Args:
            notes: 音符列表
            title: 标题
        Returns:
            格式化的简谱文本
        """
        score = MusicUtils.generate_jianpu_score(notes)
        
        output = f"""
{title}
====================

{score}

====================
生成时间: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        return output.strip() 