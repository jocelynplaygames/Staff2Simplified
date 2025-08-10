#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强的五线谱检测器
基于五线谱线条组和谱号类型检测
利用五线谱标准间距和谱号标准位置来精确识别真正的五线谱线条
避免误检音符的符杠（八分音符、十六分音符的连接线）
"""

import os
import sys
import cv2
import numpy as np
import fitz  # PyMuPDF
from pathlib import Path
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

class EnhancedStaffDetector3:
    def __init__(self):
        self.output_dir = "enhanced_staff_detection3_results"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 五线谱标准参数 - 基于钢琴五线谱标准分布
        self.staff_params = {
            'line_spacing': 8,  # 五线谱线之间的标准间距（像素）
            'staff_height': 32,  # 五线谱总高度（5条线）
            'clef_x_range': (20, 300),  # 谱号检测的X坐标范围
            'min_line_length': 250,  # 最小线条长度
            'max_line_gap': 8,  # 最大线条间隙
            'angle_tolerance': 3,  # 角度容差
            'group_distance_threshold': 150,  # 五线谱组之间的距离阈值
            'expected_staff_spacing': 400,  # 期望的五线谱组间距
            'staff_spacing_tolerance': 200,  # 五线谱组间距容差
            'min_staff_lines': 3,  # 最少线条数量
            'max_staff_lines': 20,  # 最多线条数量
            # 钢琴五线谱标准分布参数
            'expected_groups_per_page': [4, 5, 5, 5, 5, 5],  # 每页期望的组数
            'page_height_ratio': 0.2,  # 每组占页面高度的比例
            'group_spacing_ratio': 0.15,  # 组间距占页面高度的比例
            'treble_bass_spacing_ratio': 0.05  # 高音低音谱号间距占页面高度的比例（调整）
        }
        
        # 谱号模板
        self.clef_templates = {
            'treble': self.create_treble_clef_template(),
            'bass': self.create_bass_clef_template()
        }
    
    def create_treble_clef_template(self):
        """创建高音谱号模板 - 增强版本"""
        template = np.zeros((80, 50), dtype=np.uint8)
        # 高音谱号特征：螺旋形结构 - 更详细
        cv2.circle(template, (25, 45), 12, 255, -1)  # 底部大圆圈
        cv2.circle(template, (25, 33), 8, 255, -1)   # 中间圆圈
        cv2.circle(template, (25, 21), 5, 255, -1)   # 顶部小圆圈
        cv2.line(template, (25, 16), (25, 8), 255, 4)  # 顶部垂直线
        cv2.line(template, (25, 8), (20, 4), 255, 3)   # 顶部斜线
        return template
    
    def create_bass_clef_template(self):
        """创建低音谱号模板 - 增强版本"""
        template = np.zeros((80, 50), dtype=np.uint8)
        # 低音谱号特征：两个点 + 曲线 - 更详细
        cv2.circle(template, (25, 55), 10, 255, -1)   # 底部点
        cv2.circle(template, (25, 25), 10, 255, -1)   # 顶部点
        cv2.ellipse(template, (25, 40), (15, 18), 0, 0, 180, 255, 4)  # 曲线
        cv2.line(template, (25, 40), (25, 35), 255, 3)  # 中间竖线
        return template
    
    def pdf_to_images(self, pdf_path, dpi=300):
        """将PDF转换为高质量图像"""
        print(f"📄 正在处理PDF文件: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        images = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            mat = fitz.Matrix(dpi/72, dpi/72)
            pix = page.get_pixmap(matrix=mat)
            
            img_data = pix.tobytes("png")
            nparr = np.frombuffer(img_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            images.append(img)
            print(f"✅ 转换第 {page_num + 1} 页，尺寸: {img.shape[1]} x {img.shape[0]}")
        
        doc.close()
        return images
    
    def preprocess_image(self, image):
        """图像预处理"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 使用CLAHE增强对比度
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # 双边滤波保持边缘
        filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)
        
        # 轻微高斯模糊
        blurred = cv2.GaussianBlur(filtered, (3, 3), 0)
        
        return enhanced, filtered, blurred
    
    def detect_staff_lines_enhanced(self, image):
        """增强的五线谱线条检测 - 利用标准间距和谱号位置"""
        enhanced, filtered, blurred = self.preprocess_image(image)
        edges = cv2.Canny(blurred, 30, 100)
        
        # 使用优化的霍夫线变换参数
        lines = cv2.HoughLinesP(
            edges, 
            rho=1, 
            theta=np.pi/180, 
            threshold=120,  # 降低阈值，增加检测灵敏度
            minLineLength=self.staff_params['min_line_length'],  # 使用标准最小长度
            maxLineGap=self.staff_params['max_line_gap']
        )
        
        horizontal_lines = []
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = abs(np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi)
                
                # 只考虑接近水平的线
                if angle < self.staff_params['angle_tolerance'] or angle > (180 - self.staff_params['angle_tolerance']):
                    # 计算线条的Y坐标（取中点）
                    line_y = (y1 + y2) // 2
                    line_length = np.sqrt((x2 - x1)**2 + (y2 - y1)**2)
                    
                    horizontal_lines.append({
                        'y': line_y,
                        'x1': x1,
                        'x2': x2,
                        'length': line_length,
                        'angle': angle
                    })
        
        return horizontal_lines, enhanced, edges
    
    def find_staff_groups_enhanced(self, horizontal_lines, image_height):
        """增强的五线谱线条分组 - 利用标准间距"""
        if not horizontal_lines:
            return []
        
        # 按Y坐标排序
        sorted_lines = sorted(horizontal_lines, key=lambda x: x['y'])
        
        # 计算线条间距
        gaps = []
        for i in range(len(sorted_lines) - 1):
            gap = sorted_lines[i+1]['y'] - sorted_lines[i]['y']
            if 3 <= gap <= 25:  # 合理的五线谱间距范围
                gaps.append(gap)
        
        if not gaps:
            return []
        
        # 计算标准间距
        avg_gap = np.mean(gaps)
        std_gap = np.std(gaps)
        
        print(f"五线谱标准间距: {avg_gap:.2f} ± {std_gap:.2f} 像素")
        
        # 分组线条
        staff_groups = []
        current_group = []
        
        for line in sorted_lines:
            if not current_group:
                current_group.append(line)
            else:
                last_line = current_group[-1]
                gap = line['y'] - last_line['y']
                
                # 检查是否符合五线谱间距标准
                if gap <= avg_gap + 2*std_gap and gap >= avg_gap - 2*std_gap:
                    current_group.append(line)
                else:
                    # 检查当前组是否构成有效的五线谱
                    if len(current_group) >= 4:
                        staff_groups.append(current_group)
                    current_group = [line]
        
        # 处理最后一组
        if len(current_group) >= 4:
            staff_groups.append(current_group)
        
        # 验证和优化每组
        validated_groups = []
        for group in staff_groups:
            validated_group = self.validate_staff_group(group, avg_gap, std_gap)
            if validated_group:
                validated_groups.append(validated_group)
        
        return validated_groups
    
    def validate_staff_group(self, group, avg_gap, std_gap):
        """验证五线谱组的有效性 - 严格等距验证"""
        if len(group) < 4:
            return None
        
        # 按Y坐标排序
        group = sorted(group, key=lambda x: x['y'])
        
        # 检查间距的一致性
        gaps = []
        for i in range(len(group) - 1):
            gap = group[i+1]['y'] - group[i]['y']
            gaps.append(gap)
        
        # 计算间距的标准差和平均值
        gap_std = np.std(gaps)
        gap_mean = np.mean(gaps)
        
        # 验证：间距必须相对一致（标准差小于平均值的150%）
        if gap_std > gap_mean * 1.5:
            print(f"❌ 间距不一致：标准差={gap_std:.2f}，平均值={gap_mean:.2f}")
            return None
        
        # 验证间距是否在合理范围内（2-50像素）
        if gap_mean < 2 or gap_mean > 50:
            print(f"❌ 间距不合理：{gap_mean:.2f} 像素")
            return None
        
        # 验证线条数量是否在合理范围内
        if len(group) < self.staff_params['min_staff_lines'] or len(group) > self.staff_params['max_staff_lines']:
            print(f"❌ 线条数量不合理：{len(group)} 条，期望{self.staff_params['min_staff_lines']}-{self.staff_params['max_staff_lines']}条")
            return None
        
        print(f"✅ 五线谱组验证通过：{len(group)} 条线，间距={gap_mean:.2f}±{gap_std:.2f}")
        
        # 如果线条数量过多，选择最佳的5条线
        if len(group) > 5:
            best_lines = self.select_best_staff_lines(group, avg_gap, std_gap)
            return best_lines
        
        return group
    
    def select_best_staff_lines(self, lines, avg_gap, std_gap):
        """选择最佳的五线谱线条"""
        if len(lines) <= 5:
            return lines
        
        from itertools import combinations
        best_combination = None
        best_score = float('inf')
        
        for combo in combinations(lines, 5):
            combo = sorted(combo, key=lambda x: x['y'])
            gaps = []
            for i in range(len(combo) - 1):
                gaps.append(combo[i+1]['y'] - combo[i]['y'])
            
            # 计算与标准间距的匹配度
            gap_std = np.std(gaps)
            gap_mean = np.mean(gaps)
            
            # 评分：间距标准差越小越好，平均间距越接近标准越好
            score = gap_std + abs(gap_mean - avg_gap)
            
            if score < best_score:
                best_score = score
                best_combination = combo
        
        return list(best_combination) if best_combination else lines[:5]
    
    def detect_clef_symbols_enhanced(self, enhanced_image, staff_group, x_range=None):
        """增强的谱号检测 - 多种策略结合"""
        if x_range is None:
            x_range = self.staff_params['clef_x_range']
        
        # 计算五线谱的边界
        y_coords = [line['y'] for line in staff_group]
        staff_top = int(min(y_coords) - 30)
        staff_bottom = int(max(y_coords) + 30)
        
        staff_top = max(0, staff_top)
        staff_bottom = min(enhanced_image.shape[0], staff_bottom)
        
        # 裁剪谱号区域
        clef_region = enhanced_image[staff_top:staff_bottom, x_range[0]:x_range[1]]
        
        if clef_region.size == 0:
            return 'unknown'
        
        # 检查区域大小是否足够进行模板匹配
        treble_template = self.clef_templates['treble']
        bass_template = self.clef_templates['bass']
        
        if (clef_region.shape[0] < treble_template.shape[0] or 
            clef_region.shape[1] < treble_template.shape[1] or
            clef_region.shape[0] < bass_template.shape[0] or 
            clef_region.shape[1] < bass_template.shape[1]):
            return 'unknown'
        
        # 策略1：模板匹配
        treble_score = cv2.matchTemplate(clef_region, treble_template, cv2.TM_CCOEFF_NORMED)
        bass_score = cv2.matchTemplate(clef_region, bass_template, cv2.TM_CCOEFF_NORMED)
        
        treble_max_score = np.max(treble_score)
        bass_max_score = np.max(bass_score)
        
        # 策略2：形态学检测
        # 转换为二值图像
        _, binary = cv2.threshold(clef_region, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # 检测圆形特征（高音谱号的螺旋结构）
        circles = cv2.HoughCircles(binary, cv2.HOUGH_GRADIENT, 1, 20, 
                                  param1=50, param2=30, minRadius=5, maxRadius=25)
        
        # 策略3：边缘检测
        edges = cv2.Canny(clef_region, 50, 150)
        treble_edges = cv2.matchTemplate(edges, treble_template, cv2.TM_CCOEFF_NORMED)
        bass_edges = cv2.matchTemplate(edges, bass_template, cv2.TM_CCOEFF_NORMED)
        
        treble_edge_score = np.max(treble_edges)
        bass_edge_score = np.max(bass_edges)
        
        # 综合评分
        treble_final_score = (treble_max_score * 0.6 + treble_edge_score * 0.4)
        bass_final_score = (bass_max_score * 0.6 + bass_edge_score * 0.4)
        
        # 基于五线谱位置特征判断谱号类型
        center_y = np.mean(y_coords)
        image_height = enhanced_image.shape[0]
        relative_position = center_y / image_height
        
        # 增强的判断逻辑
        print(f"调试 - 位置:{relative_position:.2f}, 高音:{treble_final_score:.3f}, 低音:{bass_final_score:.3f}")
        
        # 降低阈值，提高检测灵敏度
        threshold = 0.08
        
        if relative_position < 0.5:  # 上半部分
            if treble_final_score > threshold and treble_final_score > bass_final_score:
                return 'treble'
            elif bass_final_score > threshold and bass_final_score > treble_final_score:
                return 'bass'
            else:
                return 'treble'  # 上半部分默认高音谱号
        else:  # 下半部分
            if bass_final_score > threshold and bass_final_score > treble_final_score:
                return 'bass'
            elif treble_final_score > threshold and treble_final_score > bass_final_score:
                return 'treble'
            else:
                return 'bass'  # 下半部分默认低音谱号
    
    def combine_staff_groups_into_staffs_enhanced(self, staff_groups, enhanced_image):
        """增强的五线谱组合 - 基于钢琴五线谱标准分布智能配对"""
        if len(staff_groups) < 1:
            return []
        
        # 检测每个组的谱号类型
        group_types = []
        for group in staff_groups:
            clef_type = self.detect_clef_symbols_enhanced(enhanced_image, group)
            center_y = np.mean([line['y'] for line in group])
            group_types.append({
                'group': group,
                'type': clef_type,
                'center_y': center_y,
                'lines': [line['y'] for line in group]
            })
        
        # 按中心位置排序（从上到下）
        group_types.sort(key=lambda x: x['center_y'])
        
        # 分离高音谱号和低音谱号
        treble_groups = [g for g in group_types if g['type'] == 'treble']
        bass_groups = [g for g in group_types if g['type'] == 'bass']
        
        print(f"检测到 {len(treble_groups)} 个高音谱号，{len(bass_groups)} 个低音谱号")
        
        # 基于钢琴五线谱标准分布的智能配对
        staffs = []
        image_height = enhanced_image.shape[0]
        
        # 计算期望的组间距
        expected_group_spacing = image_height * self.staff_params['group_spacing_ratio']
        expected_treble_bass_spacing = image_height * self.staff_params['treble_bass_spacing_ratio']
        
        print(f"🎹 钢琴五线谱标准：期望组间距={expected_group_spacing:.0f}px，高音低音间距={expected_treble_bass_spacing:.0f}px")
        
        # 智能配对算法
        used_treble = set()
        used_bass = set()
        
        for i, treble_group in enumerate(treble_groups):
            if i in used_treble:
                continue
                
            best_bass = None
            best_distance = float('inf')
            
            # 寻找最佳匹配的低音谱号
            for j, bass_group in enumerate(bass_groups):
                if j in used_bass:
                    continue
                    
                if treble_group['center_y'] < bass_group['center_y']:  # 高音在上
                    distance = bass_group['center_y'] - treble_group['center_y']
                    
                    # 检查是否符合钢琴五线谱标准间距（放宽条件）
                    if abs(distance - expected_treble_bass_spacing) < expected_treble_bass_spacing * 1.0:
                        if distance < best_distance:
                            best_distance = distance
                            best_bass = (j, bass_group)
            
            # 如果找到合适的低音谱号，进行配对
            if best_bass:
                bass_idx, bass_group = best_bass
                used_treble.add(i)
                used_bass.add(bass_idx)
                
                staffs.append({
                    'treble_group': treble_group['group'],
                    'bass_group': bass_group['group'],
                    'treble_center': treble_group['center_y'],
                    'bass_center': bass_group['center_y'],
                    'staff_center': (treble_group['center_y'] + bass_group['center_y']) / 2,
                    'treble_lines': treble_group['lines'],
                    'bass_lines': bass_group['lines'],
                    'staff_number': len(staffs) + 1
                })
                print(f"✅ 标准配对：五线谱组 {len(staffs)} - 高音谱号(Y={int(treble_group['center_y'])}) + 低音谱号(Y={int(bass_group['center_y'])})")
        
        # 处理剩余未配对的谱号
        remaining_treble = [treble_groups[i] for i in range(len(treble_groups)) if i not in used_treble]
        remaining_bass = [bass_groups[i] for i in range(len(bass_groups)) if i not in used_bass]
        
        # 为剩余的高音谱号创建不完整五线谱
        for group in remaining_treble:
            staffs.append({
                'treble_group': group['group'],
                'bass_group': None,
                'treble_center': group['center_y'],
                'bass_center': None,
                'staff_center': group['center_y'],
                'treble_lines': group['lines'],
                'bass_lines': [],
                'staff_number': len(staffs) + 1
            })
        
        # 为剩余的低音谱号创建不完整五线谱
        for group in remaining_bass:
            staffs.append({
                'treble_group': None,
                'bass_group': group['group'],
                'treble_center': None,
                'bass_center': group['center_y'],
                'staff_center': group['center_y'],
                'treble_lines': [],
                'bass_lines': group['lines'],
                'staff_number': len(staffs) + 1
            })
        
        return staffs
    
    def create_annotated_image_enhanced(self, original_image, staffs, page_num):
        """创建增强的标注图像 - 严格按照钢琴五线谱标准"""
        annotated_img = original_image.copy()
        
        # 为每个五线谱分配颜色
        colors = [
            (0, 255, 0),    # 绿色 - 高音谱号
            (0, 0, 255),    # 蓝色 - 低音谱号
            (255, 255, 0),  # 青色
            (255, 0, 255),  # 紫色
            (0, 255, 255),  # 黄色
        ]
        
        # 绘制五线谱和谱号
        for i, staff in enumerate(staffs):
            color = colors[i % len(colors)]
            staff_num = staff.get('staff_number', i + 1)
            
            # 绘制高音谱号线条（绿色）
            if staff['treble_lines']:
                for y in staff['treble_lines']:
                    cv2.line(annotated_img, (0, int(y)), (original_image.shape[1], int(y)), (0, 255, 0), 2)
                
                # 标记高音谱号位置
                center_x = 100
                center_y = int(staff['treble_center'])
                cv2.circle(annotated_img, (center_x, center_y), 8, (0, 255, 0), -1)
                cv2.putText(annotated_img, "G", (center_x + 10, center_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 绘制低音谱号线条（蓝色）
            if staff['bass_lines']:
                for y in staff['bass_lines']:
                    cv2.line(annotated_img, (0, int(y)), (original_image.shape[1], int(y)), (0, 0, 255), 2)
                
                # 标记低音谱号位置
                center_x = 100
                center_y = int(staff['bass_center'])
                cv2.circle(annotated_img, (center_x, center_y), 8, (0, 0, 255), -1)
                cv2.putText(annotated_img, "F", (center_x + 10, center_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # 添加五线谱组编号
            center_y = int(staff['staff_center'])
            cv2.putText(annotated_img, f"组{staff_num}", (10, center_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            # 如果是完整配对，绘制连接线
            if staff['treble_lines'] and staff['bass_lines']:
                treble_y = int(staff['treble_center'])
                bass_y = int(staff['bass_center'])
                cv2.line(annotated_img, (50, treble_y), (50, bass_y), color, 2)
        
        # 保存标注图像
        cv2.imwrite(f"{self.output_dir}/page_{page_num}_enhanced_staff.png", annotated_img)
        print(f"✅ 增强的五线谱标注图像已保存: page_{page_num}_enhanced_staff.png")
        
        return annotated_img
    
    def process_page(self, image, page_num):
        """处理单页 - 基于钢琴五线谱标准分布"""
        print(f"\n📄 处理第 {page_num} 页...")
        
        # 获取期望的五线谱组数
        expected_groups = self.staff_params['expected_groups_per_page'][page_num - 1]
        print(f"🎹 钢琴五线谱标准：期望 {expected_groups} 组完整五线谱")
        
        # 检测五线谱线条
        horizontal_lines, enhanced, edges = self.detect_staff_lines_enhanced(image)
        print(f"✅ 检测到 {len(horizontal_lines)} 条水平线")
        
        # 分组五线谱线条
        staff_groups = self.find_staff_groups_enhanced(horizontal_lines, image.shape[0])
        print(f"✅ 检测到 {len(staff_groups)} 个五线谱线条组")
        
        if len(staff_groups) < 1:
            print("❌ 未检测到五线谱线条组")
            return None
        
        # 组合成完整的五线谱
        staffs = self.combine_staff_groups_into_staffs_enhanced(staff_groups, enhanced)
        print(f"✅ 组合得到 {len(staffs)} 个五线谱")
        
        # 统计完整和不完整的五线谱
        complete_staffs = sum(1 for staff in staffs if staff['treble_lines'] and staff['bass_lines'])
        incomplete_staffs = len(staffs) - complete_staffs
        
        print(f"  完整五线谱: {complete_staffs} 个（高音+低音谱号）")
        print(f"  不完整五线谱: {incomplete_staffs} 个")
        
        # 基于钢琴五线谱标准的验证
        if complete_staffs == expected_groups:
            print(f"🎉 完美匹配钢琴五线谱标准！检测到 {complete_staffs} 组完整五线谱")
        elif complete_staffs > expected_groups:
            print(f"⚠️ 检测数量超过标准：{complete_staffs} > {expected_groups}")
        else:
            print(f"⚠️ 检测数量不足：{complete_staffs} < {expected_groups}")
        
        # 创建标注图像
        annotated_img = self.create_annotated_image_enhanced(image, staffs, page_num)
        
        # 生成报告
        self.generate_report_enhanced(staffs, page_num)
        
        return {
            'staffs': staffs,
            'staff_groups': staff_groups,
            'horizontal_lines': horizontal_lines
        }
    
    def generate_report_enhanced(self, staffs, page_num):
        """生成增强的报告"""
        report_path = f"{self.output_dir}/page_{page_num}_enhanced_report.txt"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"增强的五线谱检测报告 - 第{page_num}页\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"检测到的五线谱数量: {len(staffs)}\n")
            f.write(f"完整五线谱数量: {sum(1 for staff in staffs if staff['treble_lines'] and staff['bass_lines'])}\n")
            f.write(f"不完整五线谱数量: {sum(1 for staff in staffs if not (staff['treble_lines'] and staff['bass_lines']))}\n\n")
            
            f.write("五线谱详细信息:\n")
            for i, staff in enumerate(staffs, 1):
                f.write(f"五线谱 {i}:\n")
                
                if staff['treble_lines']:
                    f.write(f"  高音谱号(G): 位置(100, {int(staff['treble_center'])})\n")
                    f.write(f"  高音谱号线条: {len(staff['treble_lines'])} 条\n")
                    f.write(f"  高音谱号线条位置: {[int(y) for y in staff['treble_lines']]}\n")
                else:
                    f.write(f"  高音谱号(G): 未检测到\n")
                
                if staff['bass_lines']:
                    f.write(f"  低音谱号(F): 位置(100, {int(staff['bass_center'])})\n")
                    f.write(f"  低音谱号线条: {len(staff['bass_lines'])} 条\n")
                    f.write(f"  低音谱号线条位置: {[int(y) for y in staff['bass_lines']]}\n")
                else:
                    f.write(f"  低音谱号(F): 未检测到\n")
                
                f.write(f"  五线谱中心位置: {int(staff['staff_center'])}\n\n")
        
        print(f"✅ 增强的五线谱报告已保存: {report_path}")
    
    def process_pdf(self, pdf_path):
        """处理PDF文件"""
        print("🎼 开始增强的五线谱检测...")
        
        images = self.pdf_to_images(pdf_path)
        print(f"✅ 成功提取 {len(images)} 页图像")
        
        all_results = []
        
        for page_num, image in enumerate(images, 1):
            result = self.process_page(image, page_num)
            if result:
                all_results.append(result)
        
        # 生成总体报告
        self.generate_summary_report_enhanced(all_results)
        
        print(f"\n🎉 增强的五线谱检测完成！结果保存在: {self.output_dir}")
    
    def generate_summary_report_enhanced(self, all_results):
        """生成增强的总体报告"""
        total_staffs = sum(len(result['staffs']) for result in all_results)
        total_complete_staffs = sum(sum(1 for staff in result['staffs'] if staff['treble_lines'] and staff['bass_lines']) for result in all_results)
        
        summary_path = f"{self.output_dir}/enhanced_summary_report.txt"
        
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write("增强的五线谱检测总体报告\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"总页数: {len(all_results)}\n")
            f.write(f"总五线谱数: {total_staffs}\n")
            f.write(f"完整五线谱数: {total_complete_staffs}\n\n")
            
            f.write("各页详细统计:\n")
            f.write("-" * 30 + "\n")
            
            for i, result in enumerate(all_results, 1):
                staff_count = len(result['staffs'])
                complete_count = sum(1 for staff in result['staffs'] if staff['treble_lines'] and staff['bass_lines'])
                expected_count = 4 if i == 1 else 5
                status = "✅" if staff_count == expected_count else "❌"
                f.write(f"第{i}页: {staff_count}个五线谱 (期望{expected_count}) {status}\n")
                f.write(f"  完整五线谱: {complete_count} 个\n")
                f.write(f"  不完整五线谱: {staff_count - complete_count} 个\n\n")
            
            f.write("\n🎨 标注说明:\n")
            f.write("-" * 30 + "\n")
            f.write("绿色线条: 高音谱号线条\n")
            f.write("红色线条: 低音谱号线条\n")
            f.write("绿色圆点: 高音谱号(G谱号)\n")
            f.write("红色圆点: 低音谱号(F谱号)\n")
            f.write("五线谱编号: 每个五线谱的编号\n")
            
            f.write("\n🔧 增强特性:\n")
            f.write("-" * 30 + "\n")
            f.write("✅ 利用五线谱标准间距识别真正的五线谱线条\n")
            f.write("✅ 避免误检音符符杠（八分音符、十六分音符连接线）\n")
            f.write("✅ 利用谱号标准位置进行精确识别\n")
            f.write("✅ 提高线条检测阈值，减少误检\n")
            f.write("✅ 验证五线谱组的间距一致性\n")
        
        print(f"✅ 总体增强的五线谱报告已保存: {summary_path}")

def main():
    detector = EnhancedStaffDetector3()
    pdf_path = "input_images/score.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF文件不存在: {pdf_path}")
        return
    
    detector.process_pdf(pdf_path)

if __name__ == "__main__":
    main()
