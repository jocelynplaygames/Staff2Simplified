# Piano Score Recognition System

A computer vision-based system for recognizing and converting traditional Western musical notation (staff notation) to simplified notation (numerical notation).

## ⚠️ **PROJECT STATUS: ON HOLD** ⚠️

**Due to technical challenges in staff recognition, clef symbol identification, and comparison issues that cannot be resolved at this time, this project has been temporarily suspended while we explore alternative technical solutions.**

*The current implementation demonstrates basic staff detection capabilities but cannot achieve the required accuracy for practical use. We are actively seeking new approaches and technologies to overcome these limitations.*

---

## 🎯 Project Intent

This project aims to create an intelligent system that can:
- **Detect and recognize staff lines** from scanned sheet music
- **Identify musical clefs** (treble and bass clefs) 
- **Convert Western notation to simplified notation** (numerical notation)
- **Generate readable output** for musicians who prefer simplified notation

## 📊 Current Progress

### ✅ Completed Features
- **Staff Line Detection**: Accurate detection of horizontal staff lines using computer vision
- **Clef Recognition**: Automatic identification of treble (G-clef) and bass (F-clef) symbols
- **Staff Pairing**: Matching treble and bass clefs to form complete grand staffs
- **Image Annotation**: Visual marking of detected elements on original images
- **Multi-page PDF Processing**: Support for processing multi-page sheet music
- **Detailed Reporting**: Comprehensive detection reports and statistics

### 🔄 In Progress
- **Note Recognition**: Detecting individual musical notes on the staff
- **Pitch Mapping**: Converting note positions to simplified notation
- **Score Generation**: Creating final simplified output

### 📈 Current Performance
Based on recent testing with a 6-page piano score:
- **Total Staffs Detected**: 66 staff groups
- **Complete Staffs**: 6 properly paired grand staffs
- **Detection Accuracy**: ~9% for complete staff pairing (needs improvement)

## 🚨 Current Issues

### 1. Staff Pairing Accuracy
- **Problem**: Low accuracy in pairing treble and bass clefs into complete grand staffs
- **Current Rate**: Only 6 out of 66 detected staffs are properly paired
- **Impact**: Affects the quality of final simplified output

### 2. Over-detection of Staff Lines
- **Problem**: System detects more staff lines than actually exist
- **Example**: Page 1 shows 10 staffs when only 4 are expected
- **Cause**: Sensitive line detection parameters

### 3. Clef Recognition Precision
- **Problem**: Inconsistent clef symbol detection
- **Impact**: Poor staff pairing due to missed or false clef detections

### 4. Note Recognition Not Implemented
- **Problem**: Core functionality for note detection is missing
- **Impact**: Cannot generate actual simplified notation yet

## 🛠️ Technical Architecture

### Core Components
```
piano/
├── 1correct_staff_detector.py    # Main staff detection engine
├── 2enhanced_staff_detector.py   # Enhanced detection algorithms
├── enhanced_staff_detector3.py   # Latest detection improvements
├── src/
│   ├── image_processor.py        # Image preprocessing and enhancement
│   ├── pitch_mapper.py           # Note-to-simplified mapping logic
│   └── score_generator.py        # Final score generation engine
├── utils/
│   ├── image_utils.py            # Image manipulation utilities
│   ├── jianpu_renderer.py        # Simplified notation rendering
│   └── music_utils.py            # Music theory utilities
└── input_images/                 # Input PDF/Image files
```

### Detection Algorithm Pipeline

#### 1. Image Preprocessing
- **Grayscale Conversion**: Convert RGB images to grayscale for processing
- **CLAHE Contrast Enhancement**: Adaptive histogram equalization for better contrast
- **Bilateral Filtering**: Edge-preserving noise reduction
- **Gaussian Blur Smoothing**: Reduce image noise while preserving edges

#### 2. Staff Line Detection
- **Canny Edge Detection**: Identify edges in the image
- **Hough Line Transform**: Detect horizontal lines with angle filtering (±3 degrees)
- **Line Clustering**: Group nearby lines into staff groups
- **Validation**: Filter out non-staff lines based on spacing and length

#### 3. Clef Recognition
- **Template Matching**: Compare against treble and bass clef templates
- **Position-based Heuristics**: Use relative positioning for classification
- **Threshold-based Classification**: Confidence scoring for clef identification
- **Validation**: Cross-reference with staff line positions

#### 4. Staff Pairing
- **Distance-based Matching**: Pair clefs within 300 pixels
- **Position Sorting**: Order staffs by vertical position
- **Validation**: Ensure proper treble-bass pairing

## 📸 Sample Output

![Staff Detection Result](1output_correct_staff/page_1_correct_staff.png)

*Sample detection result showing staff lines (green/red) and clef symbols (colored dots)*

## 🚀 Getting Started

### Prerequisites
- **Python 3.8+** - Core programming language
- **OpenCV 4.x** - Computer vision and image processing
- **NumPy** - Numerical computing and array operations
- **PyMuPDF** - PDF file processing and manipulation
- **PIL/Pillow** - Image processing and manipulation
- **Matplotlib** - Data visualization and plotting

### Installation
```bash
# Create virtual environment
python -m venv python/venv

# Activate virtual environment
# Windows:
python/venv/Scripts/activate
# Linux/Mac:
source python/venv/bin/activate

# Install dependencies
pip install -r python/requirements.txt
```

### Usage
```bash
# Place your PDF file in input_images/ as score.pdf
# Run the staff detector
python 1correct_staff_detector.py

# For enhanced detection
python 2enhanced_staff_detector.py

# For latest improvements
python enhanced_staff_detector3.py

# Check results in respective output directories
```

## 📁 Output Structure

```
output_correct_staff/
├── page_1_correct_staff.png      # Annotated image with detections
├── page_1_correct_report.txt     # Detailed detection report
├── page_2_correct_staff.png
├── page_2_correct_report.txt
├── ...
└── correct_summary_report.txt     # Overall statistics and analysis

2enhanced_staff_detection_results/
├── page_1_enhanced_staff.png     # Enhanced detection results
├── page_1_enhanced_report.txt    # Enhanced detection report
├── ...
└── enhanced_summary_report.txt    # Enhanced analysis summary
```

## 🎨 Annotation Legend

- **Green lines**: Treble clef staff lines
- **Red lines**: Bass clef staff lines  
- **Green dots**: Treble clef (G-clef) symbols
- **Red dots**: Bass clef (F-clef) symbols
- **Colored text**: Staff numbering and identification

## 🔧 Development Roadmap

### Phase 1: Staff Detection ✅
- [x] Basic staff line detection using computer vision
- [x] Clef recognition with template matching
- [x] Staff pairing algorithms
- [x] Multi-page PDF support
- [x] Enhanced detection algorithms

### Phase 2: Note Recognition 🔄
- [ ] Individual note detection using machine learning
- [ ] Note duration recognition (whole, half, quarter notes)
- [ ] Rest symbol detection and classification
- [ ] Time signature detection and parsing
- [ ] Accidental detection (sharps, flats, naturals)

### Phase 3: Simplified Notation Conversion 🔄
- [ ] Pitch mapping to simplified notation (1-7 scale)
- [ ] Rhythm notation and timing
- [ ] Final score generation with proper formatting
- [ ] Output in multiple formats (text, image, MIDI)

### Phase 4: Optimization and Enhancement 🔄
- [ ] Improve detection accuracy with deep learning
- [ ] Performance optimization for large files
- [ ] User interface development (web/desktop)
- [ ] Batch processing support
- [ ] Real-time processing capabilities

## 🤝 Contributing

We welcome contributions to improve this project! Areas that need help:

### High Priority
1. **Improving staff pairing accuracy** - Core functionality needs enhancement
2. **Implementing note recognition algorithms** - Essential for complete functionality
3. **Optimizing detection parameters** - Better performance and accuracy

### Medium Priority
4. **Adding support for more musical symbols** - Expand recognition capabilities
5. **Creating a user-friendly interface** - Improve user experience
6. **Implementing machine learning solutions** - Modern approach to recognition

### Low Priority
7. **Adding support for different music styles** - Jazz, classical, pop notation
8. **Creating mobile applications** - iOS/Android support
9. **Adding audio playback capabilities** - Hear the converted music

## 📄 License

MIT License - see LICENSE file for details.

## 📞 Contact

For questions or contributions, please open an issue on the project repository.

---

## 📋 **Current Status Summary**

**Project Status**: ⏸️ **ON HOLD** - Temporarily suspended due to technical limitations

**Key Challenges**:
- Staff recognition accuracy issues (9% success rate)
- Clef symbol identification problems  
- Comparison and pairing difficulties
- Insufficient accuracy for practical applications
- Need for advanced machine learning approaches

**Next Steps**:
- Exploring alternative computer vision approaches
- Investigating machine learning and deep learning solutions
- Researching existing music recognition libraries (Audiveris, OMR)
- Seeking collaboration with experts in music technology
- Evaluating cloud-based OCR services for music notation

**Technical Debt**:
- Code refactoring for better maintainability
- Unit test coverage improvement
- Documentation enhancement
- Performance optimization

**Note**: While the current implementation demonstrates basic staff detection capabilities, it cannot achieve the required accuracy for practical use. The project is on hold while we explore new technical solutions to overcome these fundamental challenges. We are actively researching state-of-the-art approaches in optical music recognition (OMR) and machine learning to improve the system's performance.
