

def u(b):
    return int.from_bytes(b, "little")


class Disc:
    def __init__(self, p):
        with open(p, "rb") as stream:
            self.f = stream
            self.inspect(p)
        self.f = open(p, "rb")

    def inspect(self, p):
        self.off = 64 if str(p).lower().endswith(".mdx") else 0
        ds = [self.get(n, 2048) for n in range(16, 20)]
        d = next((d for d in ds if d[:6] == b"\2CD001" and d[88:90] == b"%/"), ds[0])
        if d[1:6] != b"CD001":
            raise ValueError("Unsupported disc")
        self.enc = "utf-16be" if d[0] == 2 else "ascii"
        self.files = {}
        self.seen = set()
        self.walk(d[156:190], "")

    def get(self, n, l):
        self.f.seek(self.off + n * 2048)
        data = self.f.read(l)
        if len(data) != l:
            raise ValueError("Short read")
        return data

    def walk(self, r, p):
        n = u(r[2:6])
        size = u(r[10:14])
        if n in self.seen:
            return
        self.seen.add(n)
        if size >= 8000000:
            raise ValueError("Directory too large")
        raw = self.get(n, size)
        i = 0
        while i < size:
            if not raw[i]:
                i = (i // 2048 + 1) * 2048
                continue
            a = raw[i : i + raw[i]]
            i += len(a)
            name = a[33 : 33 + a[32]]
            if name in [b"\0", b"\1"]:
                continue
            name = name.decode(self.enc, errors="replace").split(";")[0]
            if name in ["", ".", ".."] or "/" in name or chr(92) in name:
                raise ValueError("Invalid path")
            if a[25] & 2:
                self.walk(a, p + name + "/")
            else:
                self.files[p + name] = [u(a[2:6]), u(a[10:14])]
