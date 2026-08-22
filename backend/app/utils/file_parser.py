"""
Herramientas de Procesamiento y Análisis de Archivos
Soporta extracción de texto de archivos PDF, Markdown y TXT
"""

import os
from pathlib import Path
from typing import List, Optional


def _read_text_with_fallback(file_path: str) -> str:
    """
    Leer archivo de texto, detectando automáticamente la codificación si UTF-8 falla.

    Estrategia de recuperación multinivel:
    1. Intentar decodificar como UTF-8
    2. Usar charset_normalizer para detectar la codificación
    3. Recurrir a chardet para detección
    4. Usar UTF-8 + errors='replace' como último recurso

    Args:
        file_path: Ruta del archivo

    Returns:
        Contenido de texto decodificado
    """
    data = Path(file_path).read_bytes()
    
    # Primero intentar UTF-8
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        pass
    
    # Intentar usar charset_normalizer
    encoding = None
    try:
        from charset_normalizer import from_bytes
        best = from_bytes(data).best()
        if best and best.encoding:
            encoding = best.encoding
    except Exception:
        pass
    
    # Recurrir a chardet
    if not encoding:
        try:
            import chardet
            result = chardet.detect(data)
            encoding = result.get('encoding') if result else None
        except Exception:
            pass
    
    # Último recurso: UTF-8 con reemplazo
    if not encoding:
        encoding = 'utf-8'
    
    return data.decode(encoding, errors='replace')


class FileParser:
    """Analizador de archivos"""
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.md', '.markdown', '.txt'}
    
    @classmethod
    def extract_text(cls, file_path: str) -> str:
        """
        Extraer texto desde un archivo

        Args:
            file_path: Ruta del archivo

        Returns:
            Contenido de texto extraído
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"El archivo no existe: {file_path}")
        
        suffix = path.suffix.lower()
        
        if suffix not in cls.SUPPORTED_EXTENSIONS:
            raise ValueError(f"Formato de archivo no soportado: {suffix}")
        
        if suffix == '.pdf':
            return cls._extract_from_pdf(file_path)
        elif suffix in {'.md', '.markdown'}:
            return cls._extract_from_md(file_path)
        elif suffix == '.txt':
            return cls._extract_from_txt(file_path)
        
        raise ValueError(f"No se pudo procesar el formato de archivo: {suffix}")
    
    @staticmethod
    def _extract_from_pdf(file_path: str) -> str:
        """Extraer texto desde un PDF"""
        try:
            import fitz  # PyMuPDF
        except ImportError:
            raise ImportError("Se requiere instalar PyMuPDF: pip install PyMuPDF")
        
        text_parts = []
        with fitz.open(file_path) as doc:
            for page in doc:
                text = page.get_text()
                if text.strip():
                    text_parts.append(text)
        
        return "\n\n".join(text_parts)
    
    @staticmethod
    def _extract_from_md(file_path: str) -> str:
        """Extraer texto desde Markdown con detección automática de codificación"""
        return _read_text_with_fallback(file_path)
    
    @staticmethod
    def _extract_from_txt(file_path: str) -> str:
        """Extraer texto desde TXT con detección automática de codificación"""
        return _read_text_with_fallback(file_path)
    
    @classmethod
    def extract_from_multiple(cls, file_paths: List[str]) -> str:
        """
        Extraer texto desde múltiples archivos y combinarlos

        Args:
            file_paths: Lista de rutas de archivos

        Returns:
            Texto combinado
        """
        all_texts = []
        
        for i, file_path in enumerate(file_paths, 1):
            try:
                text = cls.extract_text(file_path)
                filename = Path(file_path).name
                all_texts.append(f"=== Documento {i}: {filename} ===\n{text}")
            except Exception as e:
                all_texts.append(f"=== Documento {i}: {file_path} (Error de extracción: {str(e)}) ===")
        
        return "\n\n".join(all_texts)


def split_text_into_chunks(
    text: str, 
    chunk_size: int = 500, 
    overlap: int = 50
) -> List[str]:
    """
    Dividir el texto en fragmentos más pequeños

    Args:
        text: Texto original
        chunk_size: Número de caracteres por fragmento
        overlap: Número de caracteres superpuestos

    Returns:
        Lista de fragmentos de texto
    """
    if len(text) <= chunk_size:
        return [text] if text.strip() else []
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Intentar dividir en el límite de una oración
        if end < len(text):
            # Buscar el separador de oración más cercano
            for sep in ['。', '！', '？', '.\n', '!\n', '?\n', '\n\n', '. ', '! ', '? ']:
                last_sep = text[start:end].rfind(sep)
                if last_sep != -1 and last_sep > chunk_size * 0.3:
                    end = start + last_sep + len(sep)
                    break
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        # El siguiente fragmento comienza desde la posición superpuesta
        start = end - overlap if end < len(text) else len(text)
    
    return chunks


