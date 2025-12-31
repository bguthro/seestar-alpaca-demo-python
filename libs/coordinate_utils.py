"""
Shared library for coordinate utilities and conversions
"""

import math
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


class CoordinateUtils:
    """Utilities for astronomical coordinate conversions"""
    
    @staticmethod
    def dms_to_decimal(degrees: int, minutes: int, seconds: float) -> float:
        """
        Convert Degrees/Minutes/Seconds to decimal degrees
        
        Args:
            degrees: Degrees component
            minutes: Minutes component (0-59)
            seconds: Seconds component (0-59.999...)
            
        Returns:
            Decimal degree value
        """
        return degrees + minutes / 60 + seconds / 3600
    
    @staticmethod
    def decimal_to_dms(decimal: float) -> Tuple[int, int, float]:
        """
        Convert decimal degrees to Degrees/Minutes/Seconds
        
        Args:
            decimal: Decimal degree value
            
        Returns:
            Tuple of (degrees, minutes, seconds)
        """
        degrees = int(decimal)
        remainder = abs(decimal - degrees) * 60
        minutes = int(remainder)
        seconds = (remainder - minutes) * 60
        
        return (degrees, minutes, seconds)
    
    @staticmethod
    def hms_to_decimal(hours: int, minutes: int, seconds: float) -> float:
        """
        Convert Hours/Minutes/Seconds to decimal hours
        
        Args:
            hours: Hours component (0-23)
            minutes: Minutes component (0-59)
            seconds: Seconds component (0-59.999...)
            
        Returns:
            Decimal hour value (0-24)
        """
        return hours + minutes / 60 + seconds / 3600
    
    @staticmethod
    def decimal_to_hms(decimal: float) -> Tuple[int, int, float]:
        """
        Convert decimal hours to Hours/Minutes/Seconds
        
        Args:
            decimal: Decimal hour value
            
        Returns:
            Tuple of (hours, minutes, seconds)
        """
        hours = int(decimal)
        remainder = (decimal - hours) * 60
        minutes = int(remainder)
        seconds = (remainder - minutes) * 60
        
        return (hours, minutes, seconds)
    
    @staticmethod
    def ra_to_degrees(ra_hours: float) -> float:
        """
        Convert Right Ascension (hours) to degrees
        
        Args:
            ra_hours: RA in hours (0-24)
            
        Returns:
            RA in degrees (0-360)
        """
        return ra_hours * 15.0
    
    @staticmethod
    def degrees_to_ra(degrees: float) -> float:
        """
        Convert degrees to Right Ascension (hours)
        
        Args:
            degrees: RA in degrees (0-360)
            
        Returns:
            RA in hours (0-24)
        """
        return degrees / 15.0
    
    @staticmethod
    def calculate_altitude_azimuth(
        ra: float,
        dec: float,
        latitude: float,
        longitude: float,
        lst: float
    ) -> Tuple[float, float]:
        """
        Convert equatorial (RA/Dec) to horizontal (Alt/Az) coordinates
        
        Args:
            ra: Right Ascension in hours (0-24)
            dec: Declination in degrees (-90 to +90)
            latitude: Observer latitude in degrees (-90 to +90)
            longitude: Observer longitude in degrees (-180 to +180)
            lst: Local Sidereal Time in hours (0-24)
            
        Returns:
            Tuple of (altitude, azimuth) in degrees
        """
        try:
            # Convert to radians
            ra_rad = math.radians(CoordinateUtils.ra_to_degrees(ra))
            dec_rad = math.radians(dec)
            lat_rad = math.radians(latitude)
            
            # Hour angle
            ha_hours = lst - ra
            if ha_hours < 0:
                ha_hours += 24
            ha_rad = math.radians(CoordinateUtils.ra_to_degrees(ha_hours))
            
            # Calculate altitude
            sin_alt = (math.sin(dec_rad) * math.sin(lat_rad) +
                      math.cos(dec_rad) * math.cos(lat_rad) * math.cos(ha_rad))
            altitude = math.degrees(math.asin(sin_alt))
            
            # Calculate azimuth
            cos_az = (math.sin(dec_rad) - math.sin(altitude * math.pi / 180) * math.sin(lat_rad))
            cos_az /= (math.cos(altitude * math.pi / 180) * math.cos(lat_rad))
            cos_az = max(-1, min(1, cos_az))  # Clamp to [-1, 1]
            
            sin_az = -math.sin(ha_rad) * math.cos(dec_rad) / math.cos(altitude * math.pi / 180)
            
            azimuth = math.degrees(math.atan2(sin_az, cos_az))
            if azimuth < 0:
                azimuth += 360
            
            return (altitude, azimuth)
        except Exception as e:
            logger.error(f"Coordinate conversion failed: {e}")
            raise
    
    @staticmethod
    def angular_distance(
        ra1: float,
        dec1: float,
        ra2: float,
        dec2: float
    ) -> float:
        """
        Calculate angular distance between two celestial objects
        
        Args:
            ra1, dec1: First object RA (hours), Dec (degrees)
            ra2, dec2: Second object RA (hours), Dec (degrees)
            
        Returns:
            Angular distance in degrees
        """
        try:
            # Convert RA to degrees
            ra1_deg = CoordinateUtils.ra_to_degrees(ra1)
            ra2_deg = CoordinateUtils.ra_to_degrees(ra2)
            
            # Convert to radians
            ra1_rad = math.radians(ra1_deg)
            dec1_rad = math.radians(dec1)
            ra2_rad = math.radians(ra2_deg)
            dec2_rad = math.radians(dec2)
            
            # Haversine formula
            dlat = dec2_rad - dec1_rad
            dlon = ra2_rad - ra1_rad
            
            a = math.sin(dlat / 2) ** 2 + math.cos(dec1_rad) * math.cos(dec2_rad) * math.sin(dlon / 2) ** 2
            c = 2 * math.asin(math.sqrt(a))
            
            distance = math.degrees(c)
            return distance
        except Exception as e:
            logger.error(f"Distance calculation failed: {e}")
            raise
