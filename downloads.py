"""Stream public HTTPS files to a new, non-executable entry in Downloads."""

import hashlib
import http.client
import ipaddress
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
from urllib.parse import urljoin, urlsplit


def https(url):
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.port not in (None, 443)
            or '\\' in url or any(ord(c) <= 32 or ord(c) == 127 for c in url)):
        raise ValueError('Use a complete HTTPS URL without credentials or whitespace')
    return parsed


def public_download(url, filename):
    if (not filename or filename.startswith('.') or Path(filename).name != filename
            or '\\' in filename or not filename.isprintable() or filename != filename.strip()):
        raise ValueError('Use a visible new filename, without directories')
    folder = Path(subprocess.check_output(['xdg-user-dir','DOWNLOAD'],text=True).strip())
    if not folder.is_absolute() or folder.resolve() == Path.home().resolve():
        raise ValueError('Configure a separate XDG Downloads directory')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = folder / filename
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f'File already exists: {destination}')

    visited = set()
    while url not in visited:
        visited.add(url)
        parsed = https(url)
        host = parsed.hostname.encode('idna').decode('ascii')
        addresses = list(dict.fromkeys(row[4][0] for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)))
        if not addresses or any(not ipaddress.ip_address(ip).is_global or ipaddress.ip_address(ip).is_multicast
                                for ip in addresses):
            raise ValueError('Downloads require a public destination on every redirect')

        def connect(address, timeout, source_address):
            for ip in addresses:
                try:
                    return socket.create_connection((ip, 443), timeout, source_address)
                except OSError as exc:
                    last = exc
            raise last

        connection = http.client.HTTPSConnection(host)
        # Pin the approved IP while retaining the original hostname for TLS and Host.
        connection._create_connection = connect
        try:
            connection.request('GET', (parsed.path or '/') + ('?' + parsed.query if parsed.query else ''),
                               headers={'User-Agent': 'Inhabyt/1.0'})
            response = connection.getresponse()
            if response.status in (301, 302, 303, 307, 308) and response.getheader('Location'):
                url = urljoin(url, response.getheader('Location'))
                continue
            if response.status != 200:
                raise RuntimeError(f'Download failed with HTTP {response.status} from {host}')
            expected = response.length
            with tempfile.NamedTemporaryFile(dir=folder, prefix='.') as output:
                shutil.copyfileobj(response, output)
                if expected is not None and output.tell() != expected:
                    raise OSError('Incomplete download')
                output.flush()
                os.fsync(output.fileno())
                os.link(output.name, destination)
            with destination.open('rb') as saved:
                return dict(path=str(destination), bytes=os.fstat(saved.fileno()).st_size,
                            sha256=hashlib.file_digest(saved, 'sha256').hexdigest())
        finally:
            connection.close()
    raise ValueError('Download redirect cycle')
