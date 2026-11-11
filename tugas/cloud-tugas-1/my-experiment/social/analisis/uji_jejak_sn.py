# Uji jejak_sn.py dengan trace sintetis berpanggilan paralel. Pemakaian: python3 -I uji_jejak_sn.py <folder analisis>
import sys; sys.path.insert(0, sys.argv[1]); import jejak_sn as j
# compose-post memanggil text (0-60) dan media (0-40) PARALEL; text memanggil url (5-25) dan mention (5-50) paralel.
P = {"p1": {"serviceName": "nginx-web-server"}, "p2": {"serviceName": "compose-post-service"},
     "p3": {"serviceName": "text-service"}, "p4": {"serviceName": "media-service"},
     "p5": {"serviceName": "url-shorten-service"}, "p6": {"serviceName": "user-mention-service"}}
def sp(i, op, p, a, d, par=None):
    return {"spanID": i, "operationName": op, "processID": p, "startTime": a, "duration": d,
            "references": [{"refType": "CHILD_OF", "spanID": par}] if par else []}
t = {"processes": P, "spans": [
    sp("a", "compose_post_client", "p1", 0, 100),
    sp("b", "compose_post_server", "p2", 2, 96, "a"),
    sp("c", "compose_text_client", "p2", 5, 60, "b"), sp("c2", "compose_text_server", "p3", 6, 58, "c"),
    sp("u", "compose_urls_client", "p3", 10, 20, "c2"), sp("u2", "compose_urls_server", "p5", 11, 18, "u"),
    sp("m", "compose_user_mentions_client", "p3", 10, 45, "c2"), sp("m2", "compose_user_mentions_server", "p6", 11, 43, "m"),
    sp("d", "compose_media_client", "p2", 5, 40, "b"), sp("d2", "compose_media_server", "p4", 6, 38, "d"),
]}
T, cp, semua = j.latency_per_service(t)
print("T", T); print("cp", cp); print("all", semua)
assert "media-service" not in cp and "url-shorten-service" not in cp
assert cp["user-mention-service"] == 45 and semua["media-service"] == 40
assert cp["text-service"] == 60 - 45 and semua["text-service"] == 60 - 45
assert cp["compose-post-service"] == 100 - 60
print("OK")
