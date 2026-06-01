import asyncio
import json
import logging

logger = logging.getLogger(__name__)

async def run_subfinder(target: str, timeout: int = 120) -> list[str]:
    """Run subfinder to discover subdomains."""
    subdomains = set()
    try:
        proc = await asyncio.create_subprocess_exec(
            'subfinder', '-d', target, '-json', '-silent',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        for line in stdout.decode().strip().splitlines():
            try:
                data = json.loads(line)
                host = data.get('host', '').strip().lower()
                if host and host.endswith(f'.{target}') or host == target:
                    subdomains.add(host)
            except json.JSONDecodeError:
                # Some lines may be plain text subdomains
                host = line.strip().lower()
                if host and (host.endswith(f'.{target}') or host == target):
                    subdomains.add(host)
        logger.info(f"subfinder found {len(subdomains)} subdomains for {target}")
    except FileNotFoundError:
        logger.warning("subfinder binary not found. Skipping subfinder discovery.")
    except asyncio.TimeoutError:
        logger.warning(f"subfinder timed out after {timeout}s for {target}")
    except Exception as e:
        logger.error(f"subfinder error: {e}")
    return list(subdomains)
