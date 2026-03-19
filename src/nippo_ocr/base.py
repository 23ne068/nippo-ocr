from abc import ABC, abstractmethod
import numpy as np
from typing import Dict, Any, Tuple, List

class BaseOCREngine(ABC):
    """
    Abstract Base Class for all OCR engines in the Nippo system.
    Any new OCR engine (Tesseract, Windows.Media.Ocr, API) must inherit from this
    to ensure interchangeability via the plugin architecture.
    """
    
    @abstractmethod
    def update_params(self, **kwargs):
        """Update internal parameters specific to the engine."""
        pass
        
    @abstractmethod
    def process_frames(self, prev_img: np.ndarray, curr_img: np.ndarray, return_debug: bool = False) -> Tuple[np.ndarray, List[Dict]]:
        """
        Compare the previous and current frame to isolate text regions.
        Returns:
            - canvas: An image containing the isolated text lines for OCR.
            - processed_lines: Metadata regarding the coordinates of extracted blocks.
        """
        pass
        
    @abstractmethod
    def run_ocr(self, canvas: np.ndarray, processed_lines: List[Dict], screen_size: Tuple[int, int] = (1920, 1080)) -> Dict[str, Any]:
        """
        Run the actual OCR processing on the canvas image.
        Returns:
            - A dictionary containing the detected items with bounding boxes and descriptions.
        """
        pass
