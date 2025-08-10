"""
图像工具函数模块
包含图像预处理、五线谱检测等功能
"""

import cv2
import numpy as np
from PIL import Image
from typing import List, Tuple, Optional

class ImageUtils:
    """图像工具类"""
    
    @staticmethod
    def load_image(image_path: str) -> np.ndarray:
        """
        加载图像
        Args:
            image_path: 图像路径
        Returns:
            图像数组
        """
        try:
            # 使用OpenCV加载图像
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"无法加载图像: {image_path}")
            return image
        except Exception as e:
            raise Exception(f"加载图像失败: {str(e)}")
    
    @staticmethod
    def preprocess_image(image: np.ndarray) -> np.ndarray:
        """
        预处理图像
        Args:
            image: 输入图像
        Returns:
            预处理后的图像
        """
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # 高斯模糊去噪
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        
        # 自适应阈值二值化
        binary = cv2.adaptiveThreshold(
            blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY_INV, 11, 2
        )
        
        # 形态学操作去除噪点
        kernel = np.ones((2, 2), np.uint8)
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    @staticmethod
    def detect_staff_lines(image: np.ndarray) -> List[Tuple[int, int]]:
        """
        检测五线谱线条
        Args:
            image: 预处理后的图像
        Returns:
            线条位置列表 [(y1, y2), ...]
        """
        # 水平线检测
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        horizontal_lines = cv2.morphologyEx(image, cv2.MORPH_OPEN, horizontal_kernel)
        
        # 查找轮廓
        contours, _ = cv2.findContours(
            horizontal_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        
        # 筛选合适的线条
        staff_lines = []
        min_line_length = image.shape[1] * 0.3  # 线条至少占图像宽度的30%
        
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            if w > min_line_length and h < 10:  # 水平线条
                staff_lines.append((y, y + h))
        
        # 按y坐标排序
        staff_lines.sort(key=lambda x: x[0])
        
        return staff_lines
    
    @staticmethod
    def extract_staff_region(image: np.ndarray, staff_lines: List[Tuple[int, int]]) -> np.ndarray:
        """
        提取五线谱区域
        Args:
            image: 原始图像
            staff_lines: 五线谱线条位置
        Returns:
            五线谱区域图像
        """
        if len(staff_lines) < 5:
            return image
        
        # 计算五线谱区域
        top_line = staff_lines[0][0]
        bottom_line = staff_lines[-1][1]
        
        # 扩展区域以包含音符
        margin = 50
        y1 = max(0, top_line - margin)
        y2 = min(image.shape[0], bottom_line + margin)
        
        return image[y1:y2, :]
    
    @staticmethod
    def detect_note_positions(image: np.ndarray, staff_lines: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
        """
        检测音符位置
        Args:
            image: 五线谱图像
            staff_lines: 五线谱线条位置
        Returns:
            音符位置列表 [(x, y), ...]
        """
        # 使用圆形检测器检测音符头
        circles = cv2.HoughCircles(
            image, cv2.HOUGH_GRADIENT, dp=1, minDist=20,
            param1=50, param2=30, minRadius=5, maxRadius=20
        )
        
        note_positions = []
        if circles is not None:
            circles = np.round(circles[0, :]).astype("int")
            for (x, y, r) in circles:
                note_positions.append((x, y))
        
        return note_positions
    
    @staticmethod
    def calculate_note_line_position(y: int, staff_lines: List[Tuple[int, int]]) -> int:
        """
        计算音符在五线谱中的位置
        Args:
            y: 音符的y坐标
            staff_lines: 五线谱线条位置
        Returns:
            位置索引 (0为最下一条线)
        """
        if len(staff_lines) < 5:
            return 0
        
        # 计算线条中心位置
        line_centers = [(line[0] + line[1]) // 2 for line in staff_lines]
        
        # 找到最近的线条位置
        min_distance = float('inf')
        best_position = 0
        
        for i, center in enumerate(line_centers):
            distance = abs(y - center)
            if distance < min_distance:
                min_distance = distance
                best_position = i
        
        # 检查是否在两条线之间
        if len(line_centers) > 1:
            for i in range(len(line_centers) - 1):
                if line_centers[i] < y < line_centers[i + 1]:
                    return i + 0.5  # 表示在两条线之间
        
        return best_position
    
    @staticmethod
    def enhance_image_contrast(image: np.ndarray) -> np.ndarray:
        """
        增强图像对比度
        Args:
            image: 输入图像
        Returns:
            增强后的图像
        """
        # 直方图均衡化
        if len(image.shape) == 3:
            # 彩色图像
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            enhanced = cv2.merge([l, a, b])
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        else:
            # 灰度图像
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(image)
        
        return enhanced
    
    @staticmethod
    def resize_image(image: np.ndarray, target_width: int = 800) -> np.ndarray:
        """
        调整图像大小
        Args:
            image: 输入图像
            target_width: 目标宽度
        Returns:
            调整后的图像
        """
        height, width = image.shape[:2]
        if width <= target_width:
            return image
        
        # 计算缩放比例
        scale = target_width / width
        target_height = int(height * scale)
        
        # 调整大小
        resized = cv2.resize(image, (target_width, target_height), 
                           interpolation=cv2.INTER_AREA)
        
        return resized
    
    @staticmethod
    def save_image(image: np.ndarray, output_path: str) -> None:
        """
        保存图像
        Args:
            image: 图像数组
            output_path: 输出路径
        """
        try:
            cv2.imwrite(output_path, image)
        except Exception as e:
            raise Exception(f"保存图像失败: {str(e)}")
    
    @staticmethod
    def draw_detection_results(image: np.ndarray, staff_lines: List[Tuple[int, int]], 
                             note_positions: List[Tuple[int, int]]) -> np.ndarray:
        """
        绘制检测结果
        Args:
            image: 原始图像
            staff_lines: 五线谱线条位置
            note_positions: 音符位置
        Returns:
            标注后的图像
        """
        result = image.copy()
        
        # 绘制五线谱线条
        for y1, y2 in staff_lines:
            cv2.line(result, (0, y1), (image.shape[1], y1), (0, 255, 0), 2)
        
        # 绘制音符位置
        for x, y in note_positions:
            cv2.circle(result, (x, y), 10, (0, 0, 255), 2)
        
        return result 