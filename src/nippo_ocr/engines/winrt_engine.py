from ..base import BaseOCREngine
import numpy as np
import cv2
import asyncio
from typing import Dict, Any, Tuple, List
import time

try:
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
    WINRT_AVAILABLE = True
except ImportError:
    WINRT_AVAILABLE = False

class WinRTEngine(BaseOCREngine):
    """
    Windows.Media.Ocr based engine implementation plugin.
    Uses the fast, local Windows 10/11 built-in OCR capability.
    """
    def __init__(self, lang="ja-JP", **kwargs):
        self.params = {"lang": lang}
        if not WINRT_AVAILABLE:
            raise ImportError("winrt-Windows.Media.Ocr is not installed. Please run: pip install winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging")
            
        language = Language(lang)
        if not OcrEngine.is_language_supported(language):
            print(f"Warning: OCR language {lang} not supported natively. Falling back to en-US.")
            language = Language("en-US")
            
        self.engine = OcrEngine.try_create_from_language(language)
        
    def update_params(self, **kwargs):
        self.params.update(kwargs)
        
    def process_frames(self, prev_img: np.ndarray, curr_img: np.ndarray, return_debug: bool = False) -> Tuple[np.ndarray, List[Dict]]:
        # Windows.Media.Ocr is extremely fast, so we run it on the whole screen.
        # But we do a simple global diff to skip processing identical static frames.
        diff = cv2.absdiff(prev_img, curr_img)
        gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray_diff, 30, 255, cv2.THRESH_BINARY)
        has_diff = np.count_nonzero(thresh) > 500  # arbitrary threshold
        
        if not has_diff:
            return (None, [], {}) if return_debug else (None, [])
            
        # The "canvas" for WinRT is just the whole image
        h, w = curr_img.shape[:2]
        processed_lines = [{
            "orig_rect": (0, 0, w, h),
            "img": curr_img,
            "scaled_size": (w, h),
            "canvas_y": 0,
            "scale_applied": 1.0,
            "block_id": 0
        }]
        
        return (curr_img, processed_lines, {"diff": diff, "has_diff": True}) if return_debug else (curr_img, processed_lines)
        
    def run_ocr(self, canvas: np.ndarray, processed_lines: List[Dict], screen_size: Tuple[int, int] = (1920, 1080)) -> Dict[str, Any]:
        if canvas is None or not processed_lines:
            return {"time": time.strftime('%H:%M:%S'), "duration": 0.0, "items": []}
            
        start_time = time.time()
        
        # Convert BGR to RGBA for WinRT
        image_rgba = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGBA)
        height, width, _ = image_rgba.shape
        
        # Create SoftwareBitmap
        bmp = SoftwareBitmap(BitmapPixelFormat.RGBA8, width, height, BitmapAlphaMode.PREMULTIPLIED)
        bmp.copy_from_buffer(memoryview(image_rgba.tobytes()))
        
        async def do_ocr():
            return await self.engine.recognize_async(bmp)
            
        try:
            # スレッドごとのEvent Loop自動作成・管理を行う
            result = asyncio.run(do_ocr())
        except RuntimeError:
            # 既に別でLoopが回っている場合（テスト等）のフォールバック
            import nest_asyncio
            nest_asyncio.apply()
            loop = asyncio.get_event_loop()
            result = loop.run_until_complete(do_ocr())
            
        log_items = []
        sw, sh = screen_size
        
        for line in result.lines:
            if not line.words:
                continue
                
            x_min = min([w.bounding_rect.x for w in line.words])
            y_min = min([w.bounding_rect.y for w in line.words])
            x_max = max([w.bounding_rect.x + w.bounding_rect.width for w in line.words])
            y_max = max([w.bounding_rect.y + w.bounding_rect.height for w in line.words])
            
            # Normalize to 0-1000
            n_ymin = int(min(1000, max(0, (y_min / sh) * 1000)))
            n_xmin = int(min(1000, max(0, (x_min / sw) * 1000)))
            n_ymax = int(min(1000, max(0, (y_max / sh) * 1000)))
            n_xmax = int(min(1000, max(0, (x_max / sw) * 1000)))
            
            log_items.append({
                "description": line.text,
                "box_2d": [n_ymin, n_xmin, n_ymax, n_xmax],
                "block_id": 0
            })
            
        return {
            "time": time.strftime('%H:%M:%S'),
            "duration": time.time() - start_time,
            "items": log_items
        }

