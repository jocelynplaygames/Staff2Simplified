import fitz
import cv2
import numpy as np
import os
from typing import List, Dict, Tuple, Optional

class StableStaffDetector:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.output_dir = "staff_detection_results"
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 更严格的检测参数
        self.clef_detection_params = {
            'treble_threshold': 0.15,  # 降低阈值，提高检测率
            'bass_threshold': 0.12,  # 进一步降低低音谱号阈值
            'search_x_range': (30, 300),
            'min_distance': 150,  # 降低最小距离
            'max_distance': 2000,  # 增加最大距离
            'nms_threshold': 0.3,  # 非极大值抑制阈值
            'min_clef_distance': 50  # 同一类型谱号之间的最小距离
        }
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """图像预处理"""
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # CLAHE对比度增强
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # 双边滤波去噪
        denoised = cv2.bilateralFilter(enhanced, 9, 75, 75)
        
        # 高斯模糊平滑
        smoothed = cv2.GaussianBlur(denoised, (3, 3), 0)
        
        return smoothed
    
    def create_treble_template(self) -> np.ndarray:
        """创建高音谱号模板"""
        template = np.zeros((80, 50), dtype=np.uint8)
        
        # 绘制高音谱号的基本形状
        # 中心圆
        cv2.circle(template, (25, 40), 8, 255, 2)
        
        # 螺旋部分
        points = np.array([
            [25, 32], [30, 28], [35, 25], [40, 25],
            [35, 30], [30, 35], [25, 40]
        ], np.int32)
        cv2.polylines(template, [points], False, 255, 2)
        
        # 垂直线
        cv2.line(template, (25, 15), (25, 45), 255, 2)
        
        return template
    
    def create_bass_template(self) -> np.ndarray:
        """创建低音谱号模板"""
        template = np.zeros((80, 50), dtype=np.uint8)
        
        # 绘制低音谱号的基本形状
        # 两个点（更明显）
        cv2.circle(template, (25, 20), 4, 255, -1)
        cv2.circle(template, (25, 50), 4, 255, -1)
        
        # 中心曲线（更清晰）
        points = np.array([
            [15, 35], [20, 32], [25, 30], [30, 32], [35, 35],
            [30, 38], [25, 40], [20, 38], [15, 35]
        ], np.int32)
        cv2.polylines(template, [points], False, 255, 2)
        
        # 垂直线（更粗）
        cv2.line(template, (25, 15), (25, 55), 255, 3)
        
        return template
    
    def apply_nms(self, detections: List[Dict], threshold: float) -> List[Dict]:
        """应用非极大值抑制去除重复检测"""
        if not detections:
            return []
        
        # 按置信度排序
        detections = sorted(detections, key=lambda x: x['confidence'], reverse=True)
        kept = []
        
        for detection in detections:
            should_keep = True
            
            for kept_detection in kept:
                # 计算两个检测之间的距离
                distance = np.sqrt((detection['x'] - kept_detection['x'])**2 + 
                                 (detection['y'] - kept_detection['y'])**2)
                
                # 如果距离太近，且当前检测的置信度较低，则抑制
                if distance < self.clef_detection_params['min_clef_distance']:
                    if detection['confidence'] < kept_detection['confidence'] * threshold:
                        should_keep = False
                        break
            
            if should_keep:
                kept.append(detection)
        
        return kept
    
    def detect_clefs_in_region(self, region: np.ndarray, y_start: int, 
                              clef_type: str) -> List[Dict]:
        """在指定区域检测谱号"""
        if clef_type == 'treble':
            template = self.create_treble_template()
            threshold = self.clef_detection_params['treble_threshold']
        else:
            template = self.create_bass_template()
            threshold = self.clef_detection_params['bass_threshold']
        
        # 模板匹配
        result = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
        locations = np.where(result >= threshold)
        
        detections = []
        for pt in zip(*locations[::-1]):  # 交换x,y坐标
            confidence = result[pt[1], pt[0]]
            x = pt[0] + self.clef_detection_params['search_x_range'][0]
            y = y_start + pt[1] + template.shape[0] // 2
            
            detections.append({
                'x': x,
                'y': y,
                'confidence': confidence,
                'type': clef_type
            })
        
        # 应用非极大值抑制
        return self.apply_nms(detections, self.clef_detection_params['nms_threshold'])
    
    def detect_staff_groups(self, image: np.ndarray) -> List[Dict]:
        """检测五线谱组"""
        height, width = image.shape[:2]
        
        # 检测高音谱号
        treble_clefs = []
        for y_start in range(0, height - 100, 100):
            y_end = min(y_start + 100, height)
            region = image[y_start:y_end, 
                          self.clef_detection_params['search_x_range'][0]:
                          self.clef_detection_params['search_x_range'][1]]
            
            if region.size > 0:
                treble_detections = self.detect_clefs_in_region(region, y_start, 'treble')
                treble_clefs.extend(treble_detections)
        
        # 检测低音谱号
        bass_clefs = []
        for y_start in range(0, height - 100, 100):
            y_end = min(y_start + 100, height)
            region = image[y_start:y_end, 
                          self.clef_detection_params['search_x_range'][0]:
                          self.clef_detection_params['search_x_range'][1]]
            
            if region.size > 0:
                bass_detections = self.detect_clefs_in_region(region, y_start, 'bass')
                bass_clefs.extend(bass_detections)
        
        print(f"检测到 {len(treble_clefs)} 个高音谱号，{len(bass_clefs)} 个低音谱号")
        
        # 配对谱号
        staff_groups = self.pair_clefs(treble_clefs, bass_clefs)
        
        return staff_groups
    
    def pair_clefs(self, treble_clefs: List[Dict], bass_clefs: List[Dict]) -> List[Dict]:
        """配对高音和低音谱号"""
        staff_groups = []
        used_trebles = set()
        used_basses = set()
        
        # 按Y坐标排序
        treble_clefs = sorted(treble_clefs, key=lambda x: x['y'])
        bass_clefs = sorted(bass_clefs, key=lambda x: x['y'])
        
        # 如果没有低音谱号，尝试基于位置预测配对
        if not bass_clefs and treble_clefs:
            print("未检测到低音谱号，尝试基于位置预测配对...")
            # 假设每个高音谱号下方约300-800像素处有对应的低音谱号
            for i, treble in enumerate(treble_clefs):
                if treble['y'] in used_trebles:
                    continue
                
                # 预测低音谱号位置
                predicted_bass_y = treble['y'] + 400  # 假设距离
                predicted_bass_x = treble['x']
                
                staff_groups.append({
                    'treble': treble,
                    'bass': {
                        'x': predicted_bass_x,
                        'y': predicted_bass_y,
                        'confidence': 0.5,
                        'type': 'bass',
                        'predicted': True
                    },
                    'distance': 400,
                    'center_y': (treble['y'] + predicted_bass_y) // 2
                })
                
                used_trebles.add(treble['y'])
                print(f"预测配对: 高音谱号({treble['x']:.1f}, {treble['y']:.1f}) "
                      f"预测低音谱号({predicted_bass_x:.1f}, {predicted_bass_y:.1f})")
        
        # 正常配对逻辑
        for treble in treble_clefs:
            if treble['y'] in used_trebles:
                continue
                
            best_bass = None
            best_distance = float('inf')
            
            for bass in bass_clefs:
                if bass['y'] in used_basses:
                    continue
                
                # 低音谱号应该在下方
                if bass['y'] <= treble['y']:
                    continue
                
                distance = abs(bass['y'] - treble['y'])
                
                # 检查距离约束
                if (self.clef_detection_params['min_distance'] <= distance <= 
                    self.clef_detection_params['max_distance']):
                    
                    if distance < best_distance:
                        best_distance = distance
                        best_bass = bass
            
            if best_bass is not None:
                staff_groups.append({
                    'treble': treble,
                    'bass': best_bass,
                    'distance': best_distance,
                    'center_y': (treble['y'] + best_bass['y']) // 2
                })
                
                used_trebles.add(treble['y'])
                used_basses.add(best_bass['y'])
                
                print(f"配对成功: 高音谱号({treble['x']:.1f}, {treble['y']:.1f}) "
                      f"低音谱号({best_bass['x']:.1f}, {best_bass['y']:.1f}) "
                      f"距离: {best_distance:.1f}")
        
        return staff_groups
    
    def create_annotated_image(self, image: np.ndarray, staff_groups: List[Dict]) -> np.ndarray:
        """创建标注图像"""
        annotated = image.copy()
        if len(annotated.shape) == 2:
            annotated = cv2.cvtColor(annotated, cv2.COLOR_GRAY2BGR)
        
        for i, group in enumerate(staff_groups):
            # 绘制高音谱号
            cv2.circle(annotated, 
                      (int(group['treble']['x']), int(group['treble']['y'])), 
                      15, (0, 255, 0), 2)
            cv2.putText(annotated, f"G{i+1}", 
                       (int(group['treble']['x']) + 20, int(group['treble']['y']) + 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            # 绘制低音谱号（区分预测和检测）
            if group['bass'].get('predicted', False):
                # 预测的低音谱号用虚线圆
                cv2.circle(annotated, 
                          (int(group['bass']['x']), int(group['bass']['y'])), 
                          15, (255, 165, 0), 2)  # 橙色
                cv2.putText(annotated, f"F{i+1}*", 
                           (int(group['bass']['x']) + 20, int(group['bass']['y']) + 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 165, 0), 1)
            else:
                # 检测到的低音谱号用实线圆
                cv2.circle(annotated, 
                          (int(group['bass']['x']), int(group['bass']['y'])), 
                          15, (255, 0, 0), 2)
                cv2.putText(annotated, f"F{i+1}", 
                           (int(group['bass']['x']) + 20, int(group['bass']['y']) + 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
            
            # 绘制连接线
            cv2.line(annotated, 
                    (int(group['treble']['x']), int(group['treble']['y'])),
                    (int(group['bass']['x']), int(group['bass']['y'])),
                    (255, 0, 255), 2)
            
            # 显示距离
            mid_x = (group['treble']['x'] + group['bass']['x']) // 2
            mid_y = (group['treble']['y'] + group['bass']['y']) // 2
            cv2.putText(annotated, f"{group['distance']:.0f}px", 
                       (int(mid_x), int(mid_y)),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 255), 1)
        
        return annotated
    
    def process_pdf(self):
        """处理PDF文件"""
        doc = fitz.open(self.pdf_path)
        total_staff_groups = 0
        page_reports = []
        
        for page_num in range(len(doc)):
            print(f"\n处理第 {page_num + 1} 页...")
            
            # 转换页面为图像
            page = doc[page_num]
            mat = fitz.Matrix(2.0, 2.0)  # 2倍放大
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            
            # 解码图像
            nparr = np.frombuffer(img_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # 预处理
            processed_image = self.preprocess_image(image)
            
            # 检测五线谱组
            staff_groups = self.detect_staff_groups(processed_image)
            
            print(f"第 {page_num + 1} 页检测到 {len(staff_groups)} 个五线谱组")
            
            # 创建标注图像
            annotated_image = self.create_annotated_image(image, staff_groups)
            
            # 保存结果
            output_path = os.path.join(self.output_dir, f"page_{page_num + 1}_annotated.png")
            cv2.imwrite(output_path, annotated_image)
            
            # 记录统计信息
            page_report = {
                'page': page_num + 1,
                'staff_groups': len(staff_groups),
                'expected': 4 if page_num == 0 else 5
            }
            page_reports.append(page_report)
            total_staff_groups += len(staff_groups)
        
        doc.close()
        
        # 生成报告
        self.generate_summary_report(page_reports, total_staff_groups)
        
        print(f"\n处理完成！总共检测到 {total_staff_groups} 个五线谱组")
        print(f"结果保存在 {self.output_dir} 目录中")
    
    def generate_summary_report(self, page_reports: List[Dict], total_staff_groups: int):
        """生成总结报告"""
        report_path = os.path.join(self.output_dir, "detection_summary.txt")
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("五线谱组检测总结报告\n")
            f.write("=" * 50 + "\n\n")
            
            for report in page_reports:
                f.write(f"第 {report['page']} 页:\n")
                f.write(f"  检测到: {report['staff_groups']} 个五线谱组\n")
                f.write(f"  期望: {report['expected']} 个五线谱组\n")
                f.write(f"  状态: {'✓' if report['staff_groups'] == report['expected'] else '✗'}\n\n")
            
            f.write(f"总计: {total_staff_groups} 个五线谱组\n")
            f.write(f"期望总计: 29 个五线谱组 (第1页4个 + 第2-6页各5个)\n")
            f.write(f"检测准确率: {total_staff_groups}/29 = {total_staff_groups/29*100:.1f}%\n")

if __name__ == "__main__":
    pdf_path = "input_images/score.pdf"
    detector = StableStaffDetector(pdf_path)
    detector.process_pdf()
