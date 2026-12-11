"""Offline screenshot observer. No game controls or input automation."""
from __future__ import annotations
import argparse, json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence
import cv2
import numpy as np

@dataclass(frozen=True)
class Detection:
    x: int
    y: int
    width: int
    height: int
    area: float
    aspect_ratio: float
    confidence: float
    label: str = "red_region_candidate"

def detect_red_regions(image: np.ndarray, min_width: int = 18, max_width: int = 220,
                        min_height: int = 2, max_height: int = 24,
                        min_aspect_ratio: float = 2.0) -> list[Detection]:
    """Find red horizontal regions in RGB image; these are not enemy labels."""
    if image is None or not isinstance(image, np.ndarray): raise ValueError("image must be a valid numpy array")
    if image.ndim != 3 or image.shape[2] != 3: raise ValueError("image must have shape (height, width, 3) in RGB order")
    if min_width <= 0 or min_height <= 0 or min_aspect_ratio <= 0: raise ValueError("thresholds must be positive")
    if max_width < min_width or max_height < min_height: raise ValueError("maximum dimensions must be >= minimum dimensions")
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    lower_a, upper_a = np.array([0,80,70],np.uint8), np.array([12,255,255],np.uint8)
    lower_b, upper_b = np.array([168,80,70],np.uint8), np.array([180,255,255],np.uint8)
    mask = cv2.bitwise_or(cv2.inRange(hsv,lower_a,upper_a),cv2.inRange(hsv,lower_b,upper_b))
    mask = cv2.morphologyEx(mask,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_RECT,(3,3)))
    mask = cv2.morphologyEx(mask,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(5,3)))
    contours,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    found=[]
    for contour in contours:
        x,y,w,h=cv2.boundingRect(contour); area=float(cv2.contourArea(contour)); aspect=w/max(h,1)
        if not (min_width<=w<=max_width and min_height<=h<=max_height) or aspect<min_aspect_ratio or area<=0: continue
        score=.5*min(w/max_width,1.0)+.5*min(aspect/8.0,1.0)
        found.append(Detection(x,y,w,h,area,round(aspect,3),round(score,3)))
    return sorted(found,key=lambda d:(d.y,d.x))

def analyze_file(image_path: Path, output_dir: Path) -> list[Detection]:
    bgr=cv2.imread(str(image_path),cv2.IMREAD_COLOR)
    if bgr is None: raise FileNotFoundError(f"Could not read image: {image_path}")
    detections=detect_red_regions(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)); annotated=bgr.copy()
    for d in detections:
        cv2.rectangle(annotated,(d.x,d.y),(d.x+d.width,d.y+d.height),(0,200,255),2)
        cv2.putText(annotated,f"candidate {d.confidence:.2f}",(d.x,max(16,d.y-6)),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,200,255),1,cv2.LINE_AA)
    output_dir.mkdir(parents=True,exist_ok=True)
    if not cv2.imwrite(str(output_dir/"annotated.png"),annotated): raise OSError("Could not write annotated.png")
    (output_dir/"detections.json").write_text(json.dumps([asdict(d) for d in detections],indent=2),encoding="utf-8")
    return detections

def main(argv: Sequence[str] | None = None) -> int:
    parser=argparse.ArgumentParser(description="Analyze a saved screenshot")
    parser.add_argument("--image",required=True,type=Path); parser.add_argument("--out",type=Path,default=Path("outputs"))
    args=parser.parse_args(argv); detections=analyze_file(args.image,args.out)
    print(f"Found {len(detections)} red-region candidate(s).")
    print(f"Annotated image: {args.out/'annotated.png'}"); print(f"JSON report: {args.out/'detections.json'}")
    return 0

if __name__ == "__main__": raise SystemExit(main())
