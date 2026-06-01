import asyncio
import logging
import tempfile
import os

logger = logging.getLogger(__name__)

async def run_nmap(hosts: list[str], timeout: int = 300) -> dict[str, list[dict]]:
    """Run nmap port scan and parse results."""
    results = {}
    if not hosts:
        return results
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write('\n'.join(hosts))
        hosts_file = f.name
    
    try:
        proc = await asyncio.create_subprocess_exec(
            'nmap', '-iL', hosts_file, '-sV', '-T4', '--top-ports', '1000', '-oX', '-',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        xml_output = stdout.decode()
        
        try:
            from libnmap.parser import NmapParser
            report = NmapParser.parse_fromstring(xml_output)
            for host in report.hosts:
                host_addr = host.address
                host_results = []
                for service in host.services:
                    host_results.append({
                        'port': service.port,
                        'service': service.service or 'unknown',
                        'state': service.state,
                        'version': f"{service.service} {service.banner}".strip() if service.banner else service.service,
                    })
                if host_results:
                    results[host_addr] = host_results
            logger.info(f"nmap scanned {len(results)} hosts")
        except ImportError:
            logger.warning("python-libnmap not installed. Skipping XML parsing.")
        except Exception as e:
            logger.error(f"nmap XML parse error: {e}")
    except FileNotFoundError:
        logger.warning("nmap binary not found. Skipping port scan.")
    except asyncio.TimeoutError:
        logger.warning(f"nmap timed out after {timeout}s")
    except Exception as e:
        logger.error(f"nmap error: {e}")
    finally:
        os.unlink(hosts_file)
    
    return results
