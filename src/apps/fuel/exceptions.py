"""Exceptions of the fuel app."""

from enum import StrEnum

from src.contrib.exceptions import FuelRouteException


class FuelErrorCode(StrEnum):
    """Error codes of the fuel app."""

    IMPORT_FAILED = "fuel_import_failed"
    GEONAMES_DOWNLOAD_FAILED = "geonames_download_failed"
    GEONAMES_INVALID_FILE = "geonames_invalid_file"


class FuelException(FuelRouteException):
    """Base exception for fuel app errors."""

    default_code = FuelErrorCode.IMPORT_FAILED


class FuelImportError(FuelException):
    """Raised when the fuel prices CSV cannot be imported."""


class GeonamesDownloadError(FuelException):
    """Raised when the GeoNames dump cannot be downloaded."""

    default_code = FuelErrorCode.GEONAMES_DOWNLOAD_FAILED


class GeonamesFileError(FuelException):
    """Raised when a GeoNames file is missing or has an unexpected layout."""

    default_code = FuelErrorCode.GEONAMES_INVALID_FILE
