import asyncio
import json
import logging
import tempfile
import os

logger = logging.getLogger(__name__)

async def run_httpx_probe(hosts: list[str], timeout: int = 180) -> list[dict]:
    """Run ProjectDiscovery httpx (pd-httpx) to probe alive hosts."""
    results = []
    if not hosts:
        return results
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write('\n'.join(hosts))
        hosts_file = f.name
    
    try:
        proc = await asyncio.create_subprocess_exec(
            'pd-httpx', '-l', hosts_file, '-json', '-silent',
            '-sc', '-title', '-td', '-fr',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        for line in stdout.decode().strip().splitlines():
            try:
                data = json.loads(line)
                results.append({
                    'host': data.get('input', data.get('host', '')).strip().lower(),
                    'status_code': data.get('status_code', data.get('status-code')),
                    'title': data.get('title', ''),
                    'tech': data.get('tech', []),
                    'final_url': data.get('url', data.get('final-url', '')),
                    'webserver': data.get('webserver', ''),
                    'content_length': data.get('content_length', data.get('content-length', 0)),
                })
            except json.JSONDecodeError:
                continue
        logger.info(f"pd-httpx probed {len(results)} alive hosts")
    except FileNotFoundError:
        logger.warning("pd-httpx binary not found. Skipping HTTP probing.")
    except asyncio.TimeoutError:
        logger.warning(f"pd-httpx timed out after {timeout}s")
    except Exception as e:
        logger.error(f"pd-httpx error: {e}")
    finally:
        os.unlink(hosts_file)
    
    return results
