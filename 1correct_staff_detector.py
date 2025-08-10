#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
正确的五线谱检测器
基于五线谱线条组和谱号类型检测
每个五线谱 = 一个高音谱号 + 一个低音谱号组成的一组
"""

import os
import sys
import cv2
import numpy as np
import fitz  # PyMuPDF
from pathlib import Path
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

class CorrectStaffDetector:
    def __init__(self):
        self.output_dir = "output_correct_staff"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 谱号模板
        self.clef_templates = {
            'treble': self.create_treble_clef_template(),
            'bass': self.create_bass_clef_template()
        }
    
    def create_treble_clef_template(self):
        """
        创建高音谱号模板
        """
        template = np.zeros((50, 30), dtype=np.uint8)
        cv2.circle(template, (15, 25), 8, 255, -1)  # 底部圆圈
        cv2.line(template, (15, 17), (15, 5), 255, 2)  # 垂直线
        cv2.circle(template, (15, 5), 3, 255, -1)  # 顶部圆圈
        return template
    
    def create_bass_clef_template(self):
        """
        创建低音谱号模板
        """
        template = np.zeros((50, 30), dtype=np.uint8)
        cv2.circle(template, (15, 35), 8, 255, -1)  # 底部圆圈
        cv2.circle(template, (15, 15), 6, 255, -1)  # 中间圆圈
        cv2.circle(template, (15, 5), 4, 255, -1)  # 顶部圆圈
        return template
    
    def pdf_to_images(self, pdf_path, dpi=300):
        """
        将PDF转换为高质量图像
        """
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
        """
        图像预处理
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 使用CLAHE增强对比度
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # 双边滤波保持边缘
        filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)
        
        # 轻微高斯模糊
        blurred = cv2.GaussianBlur(filtered, (3, 3), 0)
        
        return enhanced, filtered, blurred
    
    def detect_staff_lines(self, image):
        """
        检测五线谱线条 - 使用最准确的方法
        """
        enhanced, filtered, blurred = self.preprocess_image(image)
        edges = cv2.Canny(blurred, 30, 100)
        
        # 使用最准确的霍夫线变换参数
        lines = cv2.HoughLinesP(
            edges, 
            rho=1, 
            theta=np.pi/180, 
            threshold=100, 
            minLineLength=200, 
            maxLineGap=10
        )
        
        horizontal_lines = []
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                if abs(angle) < 3:
                    horizontal_lines.append((y1, y2))
        
        return horizontal_lines, enhanced, edges
    
    def find_staff_groups(self, horizontal_lines, image_height):
        """
        分组五线谱线条 - 使用最准确的方法
        """
        if not horizontal_lines:
            return []
        
        y_coords = set()
        for y1, y2 in horizontal_lines:
            y_coords.add(y1)
            y_coords.add(y2)
        
        y_coords = sorted(list(y_coords))
        
        gaps = []
        for i in range(len(y_coords) - 1):
            gaps.append(y_coords[i+1] - y_coords[i])
        
        reasonable_gaps = [gap for gap in gaps if 5 <= gap <= 25]
        
        if not reasonable_gaps:
            return []
        
        avg_gap = np.mean(reasonable_gaps)
        std_gap = np.std(reasonable_gaps)
        
        staff_groups = []
        current_group = []
        
        for i, y in enumerate(y_coords):
            if not current_group:
                current_group.append(y)
            else:
                last_y = current_group[-1]
                gap = y - last_y
                
                if gap <= avg_gap + 2*std_gap:
                    current_group.append(y)
                else:
                    if len(current_group) >= 4:
                        staff_groups.append(sorted(current_group))
                    current_group = [y]
        
        if len(current_group) >= 4:
            staff_groups.append(sorted(current_group))
        
        final_groups = []
        for group in staff_groups:
            if len(group) >= 4:
                if len(group) > 5:
                    best_subgroup = self.select_best_staff_lines(group, 5)
                    final_groups.append(best_subgroup)
                else:
                    final_groups.append(group)
        
        return final_groups
    
    def select_best_staff_lines(self, lines, target_count=5):
        """
        选择最佳的五线谱线条
        """
        if len(lines) <= target_count:
            return lines
        
        from itertools import combinations
        best_combination = None
        best_score = float('inf')
        
        for combo in combinations(lines, target_count):
            combo = sorted(combo)
            gaps = []
            for i in range(len(combo) - 1):
                gaps.append(combo[i+1] - combo[i])
            
            score = np.std(gaps)
            if score < best_score:
                best_score = score
                best_combination = combo
        
        return list(best_combination) if best_combination else lines[:target_count]
    
    def detect_clef_symbols(self, enhanced_image, staff_group, x_range=(50, 200)):
        """
        检测谱号符号
        """
        staff_top = int(min(staff_group) - 50)
        staff_bottom = int(max(staff_group) + 50)
        
        staff_top = max(0, staff_top)
        staff_bottom = min(enhanced_image.shape[0], staff_bottom)
        
        # 裁剪谱号区域
        clef_region = enhanced_image[staff_top:staff_bottom, x_range[0]:x_range[1]]
        
        if clef_region.size == 0:
            return 'unknown'
        
        # 使用模板匹配检测谱号
        treble_score = cv2.matchTemplate(clef_region, self.clef_templates['treble'], cv2.TM_CCOEFF_NORMED)
        bass_score = cv2.matchTemplate(clef_region, self.clef_templates['bass'], cv2.TM_CCOEFF_NORMED)
        
        treble_max_score = np.max(treble_score)
        bass_max_score = np.max(bass_score)
        
        # 基于位置和匹配分数判断谱号类型
        center_y = np.mean(staff_group)
        image_height = enhanced_image.shape[0]
        
        if center_y < image_height * 0.6:
            # 上半部分通常是高音谱号
            if treble_max_score > 0.3:
                return 'treble'
            elif bass_max_score > 0.3:
                return 'bass'
            else:
                return 'treble'  # 默认高音谱号
        else:
            # 下半部分通常是低音谱号
            if bass_max_score > 0.3:
                return 'bass'
            elif treble_max_score > 0.3:
                return 'treble'
            else:
                return 'bass'  # 默认低音谱号
    
    def combine_staff_groups_into_staffs(self, staff_groups, enhanced_image):
        """
        将五线谱线条组组合成完整的五线谱（高音谱号+低音谱号）
        """
        if len(staff_groups) < 2:
            return []
        
        # 检测每个组的谱号类型
        group_types = []
        for group in staff_groups:
            clef_type = self.detect_clef_symbols(enhanced_image, group)
            group_types.append({
                'group': group,
                'type': clef_type,
                'center_y': np.mean(group)
            })
        
        # 按中心位置排序
        group_types.sort(key=lambda x: x['center_y'])
        
        # 组合成五线谱
        staffs = []
        i = 0
        
        while i < len(group_types) - 1:
            current_group = group_types[i]
            next_group = group_types[i + 1]
            
            # 检查是否是相邻的高音谱号和低音谱号
            if (current_group['type'] == 'treble' and next_group['type'] == 'bass' and
                abs(current_group['center_y'] - next_group['center_y']) < 300):  # 300像素内
                
                staffs.append({
                    'treble_group': current_group['group'],
                    'bass_group': next_group['group'],
                    'treble_center': current_group['center_y'],
                    'bass_center': next_group['center_y'],
                    'staff_center': (current_group['center_y'] + next_group['center_y']) / 2
                })
                i += 2  # 跳过下一个组
            else:
                # 单独的高音谱号或低音谱号
                staffs.append({
                    'treble_group': current_group['group'] if current_group['type'] == 'treble' else None,
                    'bass_group': current_group['group'] if current_group['type'] == 'bass' else None,
                    'treble_center': current_group['center_y'] if current_group['type'] == 'treble' else None,
                    'bass_center': current_group['center_y'] if current_group['type'] == 'bass' else None,
                    'staff_center': current_group['center_y']
                })
                i += 1
        
        # 处理最后一个组
        if i < len(group_types):
            last_group = group_types[i]
            staffs.append({
                'treble_group': last_group['group'] if last_group['type'] == 'treble' else None,
                'bass_group': last_group['group'] if last_group['type'] == 'bass' else None,
                'treble_center': last_group['center_y'] if last_group['type'] == 'treble' else None,
                'bass_center': last_group['center_y'] if last_group['type'] == 'bass' else None,
                'staff_center': last_group['center_y']
            })
        
        return staffs
    
    def create_annotated_image(self, original_image, staffs, page_num):
        """
        创建标注图像
        """
        annotated_img = original_image.copy()
        
        # 为每个五线谱分配颜色
        colors = [
            (0, 255, 0),    # 绿色
            (255, 0, 0),    # 红色
            (0, 0, 255),    # 蓝色
            (255, 255, 0),  # 青色
            (255, 0, 255),  # 紫色
        ]
        
        # 绘制五线谱和谱号
        for i, staff in enumerate(staffs):
            color = colors[i % len(colors)]
            
            # 绘制高音谱号线条
            if staff['treble_group']:
                for y in staff['treble_group']:
                    cv2.line(annotated_img, (0, int(y)), (original_image.shape[1], int(y)), (0, 255, 0), 2)
                
                # 标记高音谱号位置
                center_x = 100
                center_y = int(staff['treble_center'])
                cv2.circle(annotated_img, (center_x, center_y), 8, (0, 255, 0), -1)
                cv2.putText(annotated_img, "G", (center_x + 10, center_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # 绘制低音谱号线条
            if staff['bass_group']:
                for y in staff['bass_group']:
                    cv2.line(annotated_img, (0, int(y)), (original_image.shape[1], int(y)), (255, 0, 0), 2)
                
                # 标记低音谱号位置
                center_x = 100
                center_y = int(staff['bass_center'])
                cv2.circle(annotated_img, (center_x, center_y), 8, (255, 0, 0), -1)
                cv2.putText(annotated_img, "F", (center_x + 10, center_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
            
            # 添加五线谱编号
            center_y = int(staff['staff_center'])
            cv2.putText(annotated_img, f"五线谱{i+1}", (10, center_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        
        # 保存标注图像
        cv2.imwrite(f"{self.output_dir}/page_{page_num}_correct_staff.png", annotated_img)
        print(f"✅ 正确的五线谱标注图像已保存: page_{page_num}_correct_staff.png")
        
        return annotated_img
    
    def process_page(self, image, page_num):
        """
        处理单页
        """
        print(f"\n📄 处理第 {page_num} 页...")
        
        # 检测五线谱线条
        horizontal_lines, enhanced, edges = self.detect_staff_lines(image)
        print(f"✅ 检测到 {len(horizontal_lines)} 条水平线")
        
        # 分组五线谱线条
        staff_groups = self.find_staff_groups(horizontal_lines, image.shape[0])
        print(f"✅ 检测到 {len(staff_groups)} 个五线谱线条组")
        
        if len(staff_groups) < 2:
            print("❌ 未检测到足够的五线谱线条组")
            return None
        
        # 组合成完整的五线谱
        staffs = self.combine_staff_groups_into_staffs(staff_groups, enhanced)
        print(f"✅ 组合得到 {len(staffs)} 个五线谱")
        
        # 统计完整和不完整的五线谱
        complete_staffs = sum(1 for staff in staffs if staff['treble_group'] and staff['bass_group'])
        incomplete_staffs = len(staffs) - complete_staffs
        
        print(f"  完整五线谱: {complete_staffs} 个（高音+低音谱号）")
        print(f"  不完整五线谱: {incomplete_staffs} 个")
        
        # 创建标注图像
        annotated_img = self.create_annotated_image(image, staffs, page_num)
        
        # 生成报告
        self.generate_report(staffs, page_num)
        
        return {
            'staffs': staffs,
            'staff_groups': staff_groups,
            'horizontal_lines': horizontal_lines
        }
    
    def generate_report(self, staffs, page_num):
        """
        生成报告
        """
        report_path = f"{self.output_dir}/page_{page_num}_correct_report.txt"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"正确的五线谱检测报告 - 第{page_num}页\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"检测到的五线谱数量: {len(staffs)}\n")
            f.write(f"完整五线谱数量: {sum(1 for staff in staffs if staff['treble_group'] and staff['bass_group'])}\n")
            f.write(f"不完整五线谱数量: {sum(1 for staff in staffs if not (staff['treble_group'] and staff['bass_group']))}\n\n")
            
            f.write("五线谱详细信息:\n")
            for i, staff in enumerate(staffs, 1):
                f.write(f"五线谱 {i}:\n")
                
                if staff['treble_group']:
                    f.write(f"  高音谱号(G): 位置(100, {int(staff['treble_center'])})\n")
                    f.write(f"  高音谱号线条: {len(staff['treble_group'])} 条\n")
                    f.write(f"  高音谱号线条位置: {[int(y) for y in staff['treble_group']]}\n")
                else:
                    f.write(f"  高音谱号(G): 未检测到\n")
                
                if staff['bass_group']:
                    f.write(f"  低音谱号(F): 位置(100, {int(staff['bass_center'])})\n")
                    f.write(f"  低音谱号线条: {len(staff['bass_group'])} 条\n")
                    f.write(f"  低音谱号线条位置: {[int(y) for y in staff['bass_group']]}\n")
                else:
                    f.write(f"  低音谱号(F): 未检测到\n")
                
                f.write(f"  五线谱中心位置: {int(staff['staff_center'])}\n\n")
        
        print(f"✅ 正确的五线谱报告已保存: {report_path}")
    
    def process_pdf(self, pdf_path):
        """
        处理PDF文件
        """
        print("🎼 开始正确的五线谱检测...")
        
        images = self.pdf_to_images(pdf_path)
        print(f"✅ 成功提取 {len(images)} 页图像")
        
        all_results = []
        
        for page_num, image in enumerate(images, 1):
            result = self.process_page(image, page_num)
            if result:
                all_results.append(result)
        
        # 生成总体报告
        self.generate_summary_report(all_results)
        
        print(f"\n🎉 正确的五线谱检测完成！结果保存在: {self.output_dir}")
    
    def generate_summary_report(self, all_results):
        """
        生成总体报告
        """
        total_staffs = sum(len(result['staffs']) for result in all_results)
        total_complete_staffs = sum(sum(1 for staff in result['staffs'] if staff['treble_group'] and staff['bass_group']) for result in all_results)
        
        summary_path = f"{self.output_dir}/correct_summary_report.txt"
        
        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write("正确的五线谱检测总体报告\n")
            f.write("=" * 60 + "\n\n")
            
            f.write(f"总页数: {len(all_results)}\n")
            f.write(f"总五线谱数: {total_staffs}\n")
            f.write(f"完整五线谱数: {total_complete_staffs}\n\n")
            
            f.write("各页详细统计:\n")
            f.write("-" * 30 + "\n")
            
            for i, result in enumerate(all_results, 1):
                staff_count = len(result['staffs'])
                complete_count = sum(1 for staff in result['staffs'] if staff['treble_group'] and staff['bass_group'])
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
        
        print(f"✅ 总体正确的五线谱报告已保存: {summary_path}")

def main():
    detector = CorrectStaffDetector()
    pdf_path = "input_images/score.pdf"
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF文件不存在: {pdf_path}")
        return
    
    detector.process_pdf(pdf_path)

if __name__ == "__main__":
    main()