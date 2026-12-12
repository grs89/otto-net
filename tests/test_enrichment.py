import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock, patch
from app.enrichment.dns import DNSEnricher
from app.enrichment.geoip import GeoIPEnricher
from app.logger import setup_logging
from app.config import settings

@pytest.mark.asyncio
async def test_dns_enricher_lookup_success():
    enricher = DNSEnricher()
    
    # Mock resolver.gethostbyaddr
    mock_result = MagicMock()
    mock_result.name = "example.com"
    
    with patch.object(enricher.resolver, 'gethostbyaddr', new_callable=AsyncMock) as mock_gethostbyaddr:
        mock_gethostbyaddr.return_value = mock_result
        
        hostname = await enricher.lookup("1.1.1.1")
        assert hostname == "example.com"
        assert enricher.cache["1.1.1.1"][0] == "example.com"
        
        # Test Cache hit
        mock_gethostbyaddr.reset_mock()
        hostname_cached = await enricher.lookup("1.1.1.1")
        assert hostname_cached == "example.com"
        mock_gethostbyaddr.assert_not_called()

@pytest.mark.asyncio
async def test_dns_enricher_lookup_failure():
    enricher = DNSEnricher()
    
    with patch.object(enricher.resolver, 'gethostbyaddr', new_callable=AsyncMock) as mock_gethostbyaddr:
        mock_gethostbyaddr.side_effect = Exception("DNS Resolution Error")
        
        hostname = await enricher.lookup("8.8.8.8")
        assert hostname is None

def test_geoip_enricher_disabled():
    with patch("geoip2.database.Reader", side_effect=FileNotFoundError):
        enricher = GeoIPEnricher()
        assert enricher.reader is None
        country, city = enricher.lookup("1.1.1.1")
        assert country is None
        assert city is None
        enricher.close()

def test_setup_logging():
    setup_logging()  # should not raise


def test_geoip_enricher_init_exception():
    with patch("geoip2.database.Reader", side_effect=RuntimeError("unexpected")):
        enricher = GeoIPEnricher()
        assert enricher.reader is None


def test_geoip_enricher_lookup_failure_with_reader():
    mock_reader = MagicMock()
    mock_reader.city.side_effect = Exception("lookup error")
    with patch("geoip2.database.Reader", return_value=mock_reader):
        enricher = GeoIPEnricher()
        country, city = enricher.lookup("1.2.3.4")
        assert country is None
        assert city is None


def test_geoip_enricher_success():
    mock_reader = MagicMock()
    mock_city_response = MagicMock()
    mock_city_response.country.name = "United States"
    mock_city_response.city.name = "Mountain View"
    mock_reader.city.return_value = mock_city_response
    
    with patch("geoip2.database.Reader", return_value=mock_reader):
        enricher = GeoIPEnricher()
        assert enricher.reader == mock_reader
        
        country, city = enricher.lookup("8.8.8.8")
        assert country == "United States"
        assert city == "Mountain View"
        
        # Test close
        enricher.close()
        mock_reader.close.assert_called_once()
