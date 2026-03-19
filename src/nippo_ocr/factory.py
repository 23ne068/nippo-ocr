def create_ocr_engine(engine_type: str = "tesseract", **kwargs):
    """
    Factory function to instantiate the requested OCR engine plugin.
    
    Args:
        engine_type (str): "tesseract" or "winrt" (Windows.Media.Ocr)
        **kwargs: Configuration parameters passed to the engine.
        
    Returns:
        BaseOCREngine instance.
    """
    engine_type = engine_type.lower()
    
    if engine_type == "tesseract":
        # Deferred import to prevent loading Tesseract/heavy libs unnecessarily if another engine is used
        from .engines.tesseract_engine import TesseractEngine
        return TesseractEngine(**kwargs)
        
    elif engine_type in ["winrt", "windows"]:
        from .engines.winrt_engine import WinRTEngine
        return WinRTEngine(**kwargs)
        
    else:
        raise ValueError(f"Unknown OCR engine type: {engine_type}. Choose 'tesseract' or 'winrt'.")
