"""
Shared library for image processing operations
"""

import struct
from typing import Tuple, List
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Handles image processing operations for telescope imaging"""
    
    @staticmethod
    def debayer_bayer_rggb(
        data: bytes, 
        width: int, 
        height: int
    ) -> Tuple[List[int], List[int], List[int]]:
        """
        Debayer RGGB Bayer pattern to RGB channels
        
        Args:
            data: Raw Bayer image data
            width: Image width in pixels
            height: Image height in pixels
            
        Returns:
            Tuple of (red_channel, green_channel, blue_channel)
        """
        try:
            # Convert bytes to pixel values
            pixels = struct.unpack(f'{len(data)}B', data)
            
            red = []
            green = []
            blue = []
            
            for y in range(height):
                for x in range(width):
                    idx = y * width + x
                    
                    # RGGB pattern
                    if y % 2 == 0:  # Even rows: R, G
                        if x % 2 == 0:  # Even col: Red
                            red.append(pixels[idx])
                        else:  # Odd col: Green
                            green.append(pixels[idx])
                    else:  # Odd rows: G, B
                        if x % 2 == 0:  # Even col: Green
                            green.append(pixels[idx])
                        else:  # Odd col: Blue
                            blue.append(pixels[idx])
            
            return (red, green, blue)
        except Exception as e:
            logger.error(f"Debayering failed: {e}")
            raise
    
    @staticmethod
    def normalize_image(
        data: List[int], 
        min_val: int = 0, 
        max_val: int = 255
    ) -> List[int]:
        """
        Normalize image data to a specified range
        
        Args:
            data: Image pixel data
            min_val: Minimum output value
            max_val: Maximum output value
            
        Returns:
            Normalized image data
        """
        if not data:
            return data
        
        data_min = min(data)
        data_max = max(data)
        data_range = data_max - data_min
        
        if data_range == 0:
            return [min_val] * len(data)
        
        normalized = [
            int(((x - data_min) / data_range) * (max_val - min_val) + min_val)
            for x in data
        ]
        return normalized
    
    @staticmethod
    def apply_histogram_equalization(data: List[int]) -> List[int]:
        """
        Apply histogram equalization to improve image contrast
        
        Args:
            data: Image pixel data
            
        Returns:
            Equalized image data
        """
        try:
            # Create histogram
            histogram = [0] * 256
            for pixel in data:
                histogram[min(255, max(0, pixel))] += 1
            
            # Calculate cumulative distribution
            cdf = []
            cumsum = 0
            max_pixel = max(data) if data else 255
            
            for count in histogram:
                cumsum += count
                cdf.append(cumsum)
            
            # Normalize CDF
            cdf_min = min(cdf)
            cdf_range = max(cdf) - cdf_min
            
            if cdf_range == 0:
                return data
            
            # Apply histogram equalization
            equalized = [
                int(((cdf[min(255, max(0, pixel))] - cdf_min) / cdf_range) * 255)
                for pixel in data
            ]
            return equalized
        except Exception as e:
            logger.error(f"Histogram equalization failed: {e}")
            return data
