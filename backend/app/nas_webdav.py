"""WebDAV de lecture intégré : montage avec client à bearer configurable, sans Basic."""

import asyncio
import os
from urllib.parse import quote
from xml.etree.ElementTree import Element, ParseError, SubElement, fromstring, tostring

from fastapi import APIRouter, HTTPException, Request, Response

from app import nas, nas_fs
from app.core.auth import CurrentUser
from app.core.config import settings

router = APIRouter(prefix="/api/v1/dav", tags=["webdav"])
METHODS = [
    "OPTIONS",
    "PROPFIND",
    "GET",
    "HEAD",
    "PUT",
    "DELETE",
    "MKCOL",
    "MOVE",
    "COPY",
    "LOCK",
    "UNLOCK",
    "PROPPATCH",
]
ALLOW = "OPTIONS, PROPFIND, GET, HEAD"


def property_response(
    parent: Element,
    href: str,
    directory: bool,
    size: int = 0,
    requested: list[str] | None = None,
) -> None:
    response = SubElement(parent, "{DAV:}response")
    SubElement(response, "{DAV:}href").text = href
    known = {"{DAV:}resourcetype", "{DAV:}getcontentlength", "{DAV:}getcontenttype"}
    selected = requested if requested is not None else sorted(known)
    for supported in (True, False):
        names = [name for name in selected if (name in known) == supported]
        if not names:
            continue
        propstat = SubElement(response, "{DAV:}propstat")
        prop = SubElement(propstat, "{DAV:}prop")
        for name in names:
            node = SubElement(prop, name)
            if supported:
                if name == "{DAV:}resourcetype" and directory:
                    SubElement(node, "{DAV:}collection")
                elif name == "{DAV:}getcontentlength":
                    node.text = str(size if not directory else 0)
                elif name == "{DAV:}getcontenttype":
                    node.text = "httpd/unix-directory" if directory else "application/octet-stream"
        SubElement(propstat, "{DAV:}status").text = (
            "HTTP/1.1 200 OK" if supported else "HTTP/1.1 404 Not Found"
        )


@router.api_route("", methods=METHODS)
@router.api_route("/{resource:path}", methods=METHODS)
async def dav(request: Request, user: CurrentUser, resource: str = "") -> Response:
    if not settings.nas_enabled or not settings.nas_webdav_enabled:
        raise HTTPException(403, "WebDAV désactivé")
    if request.method not in {"OPTIONS", "PROPFIND", "GET", "HEAD"}:
        raise HTTPException(405, "Montage lecture seule", headers={"Allow": ALLOW})
    if request.method == "OPTIONS":
        # Pas d'annonce DAV classe 1 : propriétés arbitraires/écriture non implémentées.
        return Response(status_code=204, headers={"Allow": ALLOW, "Cache-Control": "no-store"})
    # Starlette décode une fois le chemin ; parts refuse %, backslash, .., noms cachés.
    components = resource.rstrip("/").split("/") if resource.rstrip("/") else []
    root = components[0] if components else ""
    path = "/".join(components[1:])
    if request.method in {"GET", "HEAD"}:
        if not root or not path:
            raise HTTPException(405, "Collection sans contenu", headers={"Allow": ALLOW})
        return await nas.download(user, request, root, path)
    depth = request.headers.get("depth", "infinity")
    if depth not in {"0", "1"}:
        raise HTTPException(403, "Depth 0 ou 1 requis")
    # XML UTF-8 borné ; DTD/entités/commentaires et encodages à octets nuls refusés.
    # Lecture bornée y compris corps chunked, sans request.body() non borné.
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 4096:
            raise HTTPException(413, "PROPFIND trop volumineux")
    requested: list[str] | None = None
    if body:
        try:
            text = bytes(body).decode("utf-8", errors="strict")
            if "<!" in text or "\x00" in text:
                raise ValueError("Déclaration XML refusée")
            document = fromstring(text)  # noqa: S314 — entrée 4 Kio UTF-8 sans DTD/entité
            if document.tag != "{DAV:}propfind" or len(document) != 1:
                raise ValueError("PROPFIND invalide")
            selection = document[0]
            if selection.tag == "{DAV:}prop":
                if len(selection) > 32 or any(len(child) for child in selection):
                    raise ValueError("Propriétés invalides")
                requested = list(dict.fromkeys(child.tag for child in selection))
            elif selection.tag != "{DAV:}allprop" or len(selection):
                raise ValueError("Projection refusée")
        except (ValueError, ParseError, UnicodeError):
            raise HTTPException(422, "PROPFIND UTF-8 allprop/prop requis") from None

    def emit(parent: Element, href: str, directory: bool, size: int = 0) -> None:
        property_response(parent, href, directory, size, requested)

    multi = Element("{DAV:}multistatus")
    prefix = "/api/v1/dav/"
    async with nas.guarded(), nas.lock:
        if not components:
            emit(multi, prefix, True)
            if depth == "1":
                for alias in sorted(settings.nas_roots):
                    emit(multi, prefix + quote(alias, safe="") + "/", True)
        else:
            target = nas.root_path(root)
            nas_fs.parts(path)
            folder, name = nas.parent(path) if path else ("", "")
            is_directory = True
            size = 0
            if name:
                with nas_fs.directory(target, user.id, folder) as fd:
                    try:
                        child = os.open(name, nas_fs.DIRECTORY, dir_fd=fd)
                    except NotADirectoryError:
                        child = nas_fs.regular(fd, name)
                        is_directory = False
                    try:
                        if os.fstat(child).st_dev != os.fstat(fd).st_dev:
                            raise ValueError("Montage traversant")
                        size = os.fstat(child).st_size
                    finally:
                        os.close(child)
            href = prefix + quote(root + ("/" + path if path else ""), safe="/")
            if is_directory:
                href += "/"
            emit(multi, href, is_directory, size)
            if is_directory and depth == "1":
                entries = await asyncio.to_thread(nas_fs.listing, target, user.id, path)
                for entry in entries:
                    child_dir = entry["kind"] == "directory"
                    emit(
                        multi,
                        href + quote(str(entry["name"]), safe="") + ("/" if child_dir else ""),
                        child_dir,
                        int(str(entry["bytes"])) if not child_dir else 0,
                    )
        await nas.audit(user, "nas.download", root or "dav", "requested")
    return Response(
        tostring(multi, encoding="utf-8", xml_declaration=True),
        status_code=207,
        media_type="application/xml",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )
