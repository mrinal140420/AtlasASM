import logging
import re
import httpx

logger = logging.getLogger(__name__)

async def query_crtsh(target: str, timeout: int = 30) -> list[str]:
    """Query crt.sh for certificate transparency subdomains."""
    subdomains = set()
    url = f"https://crt.sh/?q=%.{target}&output=json"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            entries = resp.json()
            for entry in entries:
                for field in ['common_name', 'name_value']:
                    value = entry.get(field, '')
                    for name in value.split('\n'):
                        name = name.strip().lower()
                        name = name.lstrip('*.')
                        if name and (name.endswith(f'.{target}') or name == target):
                            if re.match(r'^[a-z0-9][a-z0-9.-]*$', name):
                                subdomains.add(name)
        logger.info(f"crt.sh found {len(subdomains)} subdomains for {target}")
    except Exception as e:
        logger.error(f"crt.sh query error: {e}")
    return list(subdomains)
