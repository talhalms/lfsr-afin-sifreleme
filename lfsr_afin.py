import secrets
from typing import Any, Dict, List, Tuple

# =============================================================================
# 29 HARFLİ TÜRK ALFABESİ (Z_29 ASAL CİSMİ)
# A=0, B=1, C=2, Ç=3, ..., Y=27, Z=28
# =============================================================================

TR_ALFABE: str = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"
HARF_TO_NUM: Dict[str, int] = {ch: idx for idx, ch in enumerate(TR_ALFABE)}
NUM_TO_HARF: Dict[int, str] = {idx: ch for idx, ch in enumerate(TR_ALFABE)}

# Sunumdaki varsayılan 128-bit başlangıç fazı (tohum)
VARSAYILAN_TOHUM_HEX: str = "A5C39E4B72D8F16A3C846B19D05E47A2"

# İlkel Polinom: f(x) = x^128 + x^7 + x^2 + x + 1
# Geri Besleme Kuralı: z_{t+128} = z_t XOR z_{t+1} XOR z_{t+2} XOR z_{t+7}
# (1., 2., 3. ve 8. kutular -> 0-indeksli: 0, 1, 2, 7)
LFSR_TAP_INDEKSLERI: Tuple[int, ...] = (0, 1, 2, 7)


def tr_buyut(metin: str) -> str:
    """Türkçe karakter kurallarına uygun büyük harf dönüşümü (i->İ, ı->I)."""
    return (
        metin.replace("i", "İ")
        .replace("ı", "I")
        .replace("ç", "Ç")
        .replace("ğ", "Ğ")
        .replace("ö", "Ö")
        .replace("ş", "Ş")
        .replace("ü", "Ü")
        .upper()
    )


def tr_kucult(metin: str) -> str:
    """Türkçe karakter kurallarına uygun küçük harf dönüşümü (İ->i, I->ı)."""
    return (
        metin.replace("İ", "i")
        .replace("I", "ı")
        .replace("Ç", "ç")
        .replace("Ğ", "ğ")
        .replace("Ö", "ö")
        .replace("Ş", "ş")
        .replace("Ü", "ü")
        .lower()
    )


def tohum_temizle_ve_dogrula(tohum_hex: str) -> str:
    """32 karakterlik (128-bit) sıfırdan farklı Hex tohumunu doğrular."""
    temiz = tohum_hex.strip().replace(" ", "").replace("0x", "").replace("0X", "").upper()
    if len(temiz) != 32:
        raise ValueError("128-bit LFSR başlangıç fazı (S₀) tam 32 Hex karakter (0-9, A-F) olmalıdır.")
    try:
        deger = int(temiz, 16)
    except ValueError as exc:
        raise ValueError("Başlangıç fazı yalnızca geçerli Hex karakterler (0-9, A-F) içermelidir.") from exc
    if deger == 0:
        raise ValueError("LFSR başlangıç fazı (S₀) tamamen 0 olamaz.")
    return temiz


def rastgele_tohum_uret() -> str:
    """Kriptografik secrets modülüyle sıfırdan farklı 128-bit (32 Hex) tohum üretir."""
    while True:
        val = secrets.randbits(128)
        if val != 0:
            return f"{val:032X}"


def mod29_ters(a: int) -> int:
    """Z_29 asal cisminde 1 <= a <= 28 için a^(-1) mod 29 çarpımsal tersini döner."""
    a_mod = a % 29
    if a_mod == 0:
        raise ValueError("0 sayısının mod 29'da çarpımsal tersi yoktur.")
    return pow(a_mod, -1, 29)


def mod29_ters_tablosu() -> List[Dict[str, int]]:
    """Z_29'daki tüm 28 sıfırdan farklı elemanın çarpımsal ters tablosu."""
    return [
        {"a": a, "a_ters": mod29_ters(a), "carpim": a * mod29_ters(a)}
        for a in range(1, 29)
    ]


# =============================================================================
# 128-BİT İLKEL POLİNOMLU LFSR
# f(x) = x^128 + x^7 + x^2 + x + 1  (Periyot: 2^128 - 1)
# z_{t+128} = z_t XOR z_{t+1} XOR z_{t+2} XOR z_{t+7}
# =============================================================================

class LFSR128:
    def __init__(self, tohum_hex: str = VARSAYILAN_TOHUM_HEX):
        self.tohum_hex: str = tohum_temizle_ve_dogrula(tohum_hex)
        bin_str = f"{int(self.tohum_hex, 16):0128b}"
        # state[0] = 1. kutu (z_t), state[1] = 2. kutu (z_{t+1}),
        # state[2] = 3. kutu (z_{t+2}), state[7] = 8. kutu (z_{t+7})
        self.durum: List[int] = [int(ch) for ch in bin_str]
        self.toplam_darbe: int = 0

    def durum_hex(self) -> str:
        val = int("".join(str(b) for b in self.durum), 2)
        return f"{val:032X}"

    def durum_bin(self) -> str:
        return "".join(str(b) for b in self.durum)

    def sonraki_bit_izli(self) -> Dict[str, Any]:
        """Tek saat darbesi: 1., 2., 3. ve 8. kutuyu XOR'lar, sola kaydırır ve yeni biti döner."""
        b1 = self.durum[0]
        b2 = self.durum[1]
        b3 = self.durum[2]
        b8 = self.durum[7]
        yeni_bit = b1 ^ b2 ^ b3 ^ b8
        self.durum = self.durum[1:] + [yeni_bit]
        self.toplam_darbe += 1
        return {
            "darbe_no": self.toplam_darbe,
            "b1": b1,
            "b2": b2,
            "b3": b3,
            "b8": b8,
            "yeni_bit": yeni_bit,
            "durum_hex": self.durum_hex(),
            "ilk_16_bit": "".join(str(x) for x in self.durum[:16]),
            "son_8_bit": "".join(str(x) for x in self.durum[-8:]),
        }

    def sonraki_bit(self) -> int:
        yeni_bit = self.durum[0] ^ self.durum[1] ^ self.durum[2] ^ self.durum[7]
        self.durum = self.durum[1:] + [yeni_bit]
        self.toplam_darbe += 1
        return yeni_bit

    def sonraki_10bit_paket_izli(self) -> Dict[str, Any]:
        """Her harf için 10 bit (5 bit u_i + 5 bit v_i) üretip (a_i, b_i) anahtarını hesaplar."""
        onceki_hex = self.durum_hex()
        onceki_bin = self.durum_bin()
        bit_izleri = [self.sonraki_bit_izli() for _ in range(10)]
        bitler = [iz["yeni_bit"] for iz in bit_izleri]

        u_bits = "".join(str(b) for b in bitler[:5])
        v_bits = "".join(str(b) for b in bitler[5:])
        u_val = int(u_bits, 2)
        v_val = int(v_bits, 2)

        # +1 kuralı a_i in {1, ..., 28} aralığını garanti eder (a_i = 0 olamaz)
        a_i = 1 + (u_val % 28)
        b_i = v_val % 29
        a_ters = mod29_ters(a_i)

        return {
            "onceki_hex": onceki_hex,
            "onceki_bin": onceki_bin,
            "sonraki_hex": self.durum_hex(),
            "sonraki_bin": self.durum_bin(),
            "bit_izleri": bit_izleri,
            "u_bits": u_bits,
            "v_bits": v_bits,
            "paket_10bit": f"{u_bits} | {v_bits}",
            "u_val": u_val,
            "v_val": v_val,
            "a_i": a_i,
            "b_i": b_i,
            "a_ters": a_ters,
        }

    def sonraki_anahtar_hizli(self) -> Tuple[int, int]:
        """Hızlı anahtar çekimi (kriptoanaliz tam arama deneyi için)."""
        d = self.durum
        u_val = 0
        for _ in range(5):
            nb = d[0] ^ d[1] ^ d[2] ^ d[7]
            d.pop(0)
            d.append(nb)
            u_val = (u_val << 1) | nb
        v_val = 0
        for _ in range(5):
            nb = d[0] ^ d[1] ^ d[2] ^ d[7]
            d.pop(0)
            d.append(nb)
            v_val = (v_val << 1) | nb
        self.toplam_darbe += 10
        return 1 + (u_val % 28), v_val % 29


# =============================================================================
# LFSR TABANLI DİNAMİK AFİN ŞİFRELEME MOTORU (Z_29)
# =============================================================================

class LFSRAfin:
    def __init__(self, tohum_hex: str = VARSAYILAN_TOHUM_HEX):
        self.tohum_hex: str = tohum_temizle_ve_dogrula(tohum_hex)

    def sifrele(self, acik_metin: str, harf_disi_koru: bool = True) -> Tuple[str, List[Dict[str, Any]]]:
        """
        c_i ≡ a_i * p_i + b_i (mod 29)
        Her geçerli Türk alfabesi harfi için LFSR'den 10 bit (u_i | v_i) çekilir.
        """
        lfsr = LFSR128(self.tohum_hex)
        buyuk = tr_buyut(acik_metin)
        cikti: List[str] = []
        izler: List[Dict[str, Any]] = []
        harf_no = 0

        for ch in buyuk:
            if ch not in HARF_TO_NUM:
                if harf_disi_koru:
                    cikti.append(ch)
                continue

            harf_no += 1
            p_i = HARF_TO_NUM[ch]
            pkt = lfsr.sonraki_10bit_paket_izli()
            a_i = int(pkt["a_i"])
            b_i = int(pkt["b_i"])
            ham_sonuc = a_i * p_i + b_i
            c_i = ham_sonuc % 29
            c_harf = NUM_TO_HARF[c_i]

            cikti.append(c_harf)
            izler.append({
                "sira": harf_no,
                "acik_harf": ch,
                "p_i": p_i,
                "sifreli_harf": c_harf,
                "c_i": c_i,
                "ham_sonuc": ham_sonuc,
                "a_i": a_i,
                "b_i": b_i,
                "a_ters": pkt["a_ters"],
                "u_bits": pkt["u_bits"],
                "v_bits": pkt["v_bits"],
                "paket_10bit": pkt["paket_10bit"],
                "u_val": pkt["u_val"],
                "v_val": pkt["v_val"],
                "onceki_hex": pkt["onceki_hex"],
                "sonraki_hex": pkt["sonraki_hex"],
                "bit_izleri": pkt["bit_izleri"],
            })

        return "".join(cikti), izler

    def coz(self, sifreli_metin: str, harf_disi_koru: bool = True) -> Tuple[str, List[Dict[str, Any]]]:
        """
        p_i ≡ a_i^(-1) * (c_i - b_i) (mod 29)
        Alıcı aynı başlangıç fazı (S_0) ile aynı (a_i, b_i) dizisini üretir.
        """
        lfsr = LFSR128(self.tohum_hex)
        buyuk = tr_buyut(sifreli_metin)
        cikti: List[str] = []
        izler: List[Dict[str, Any]] = []
        harf_no = 0

        for ch in buyuk:
            if ch not in HARF_TO_NUM:
                if harf_disi_koru:
                    cikti.append(ch)
                continue

            harf_no += 1
            c_i = HARF_TO_NUM[ch]
            pkt = lfsr.sonraki_10bit_paket_izli()
            a_i = int(pkt["a_i"])
            b_i = int(pkt["b_i"])
            a_ters = int(pkt["a_ters"])
            fark = c_i - b_i
            ham_carpim = a_ters * fark
            p_i = ham_carpim % 29
            p_harf = NUM_TO_HARF[p_i]

            cikti.append(p_harf)
            izler.append({
                "sira": harf_no,
                "sifreli_harf": ch,
                "c_i": c_i,
                "cozulen_harf": p_harf,
                "p_i": p_i,
                "a_i": a_i,
                "b_i": b_i,
                "a_ters": a_ters,
                "fark": fark,
                "ham_carpim": ham_carpim,
                "u_bits": pkt["u_bits"],
                "v_bits": pkt["v_bits"],
                "paket_10bit": pkt["paket_10bit"],
                "u_val": pkt["u_val"],
                "v_val": pkt["v_val"],
            })

        return "".join(cikti), izler

    def sifrele_hizli(self, temiz_indeksler: List[int]) -> List[int]:
        """Yalnızca Z_29 harf indeksleri üzerinde hızlı şifreleme."""
        lfsr = LFSR128(self.tohum_hex)
        sonuc: List[int] = []
        for p_i in temiz_indeksler:
            a_i, b_i = lfsr.sonraki_anahtar_hizli()
            sonuc.append((a_i * p_i + b_i) % 29)
        return sonuc

    def coz_hizli(self, sifreli_indeksler: List[int]) -> List[int]:
        """Yalnızca Z_29 harf indeksleri üzerinde hızlı deşifreleme."""
        lfsr = LFSR128(self.tohum_hex)
        sonuc: List[int] = []
        for c_i in sifreli_indeksler:
            a_i, b_i = lfsr.sonraki_anahtar_hizli()
            sonuc.append((pow(a_i, -1, 29) * (c_i - b_i)) % 29)
        return sonuc


if __name__ == "__main__":
    motor = LFSRAfin(VARSAYILAN_TOHUM_HEX)
    ct, enc_iz = motor.sifrele("TALHA")
    pt, dec_iz = motor.coz(ct)
    assert ct == "YCÇPH", f"Beklenen YCÇPH, gelen {ct}"
    assert pt == "TALHA", f"Beklenen TALHA, gelen {pt}"
    beklenen = [
        ("T", 23, "10011 | 00010", 20, 2, 16, "Y", 27),
        ("A", 0,  "00010 | 11111", 3,  2, 10, "C", 2),
        ("L", 14, "11100 | 10010", 1, 18,  1, "Ç", 3),
        ("H", 9,  "01001 | 10000", 10, 16, 3, "P", 19),
        ("A", 0,  "01110 | 01001", 15,  9, 2, "H", 9),
    ]
    for iz, b in zip(enc_iz, beklenen):
        assert (iz["acik_harf"], iz["p_i"], iz["paket_10bit"], iz["a_i"], iz["b_i"], iz["a_ters"], iz["sifreli_harf"], iz["c_i"]) == b
    print("Sunum doğrulaması (TALHA -> YCÇPH -> TALHA): %100 BAŞARILI!")
