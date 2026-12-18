# kelime-defteri

Türkçe konuşan biri için küçük bir kelime defteri. Yabancı dilde öğrendiğin
kelimeleri anlamlarıyla kaydedersin, listelersin, kendini sınarsın ve defteri
paylaşmak için bir HTML sayfasına dökersin.

## Teknoloji

- Python 3.9+, yalnızca standart kütüphane. Kurulum gerektirmez.
- Giriş noktası: proje kökünde `kelime` (çalıştırılabilir) ve `python3 -m kelime`.
- Testler: `python3 -m unittest discover -s tests`.

## Komutlar

Tüm mesajlar Türkçe. Başarıda çıkış kodu 0, hatada 1, yanlış kullanımda 2.
Hata mesajları stderr'e, normal çıktı stdout'a gider. `kelime --help` ve her
komutun `--help`'i Türkçe açıklama gösterir.

### ekle

`kelime ekle <kelime> <anlam> [--ornek "örnek cümle"]`

- Kelimeyi kaydeder, `Eklendi: <kelime>` yazar.
- Aynı kelime ikinci kez eklenemez (büyük/küçük harf duyarsız, Türkçe
  kurallarıyla: `I`/`ı` ve `İ`/`i`). Mesaj: `Zaten var: <kelime>`.

### liste

`kelime liste [--ara <metin>]`

- Kelimeleri Türkçe alfabe sırasıyla listeler (ç, c'den sonra; ş, s'den sonra).
- Her satırda kelime, anlam, varsa örnek cümle ve quiz istatistiği (`✓2 ✗1`).
- `--ara` kelimede veya anlamda geçen metne göre süzer (harf duyarsız).
- Defter boşsa `Defter boş.` yazar.

### sil

`kelime sil <kelime>`

- Kelimeyi siler, `Silindi: <kelime>` yazar. Yoksa `Bulunamadı: <kelime>`.

### quiz

`kelime quiz [--adet N]` (varsayılan 5)

- Rastgele seçilen kelimelerin anlamını sorar, cevabı stdin'den okur.
- Cevap, boşluklar kırpılıp harf duyarsız karşılaştırılır.
- Her kelime için doğru/yanlış sayısı saklanır.
- Sonunda skoru yazar: `Skor: 2/3`.
- N, kelime sayısından büyükse her kelime bir kez sorulur. Defter boşsa
  `Önce kelime ekle.` yazar ve 1 ile çıkar.

### disa-aktar

`kelime disa-aktar <dosya.html>`

- Tek başına açılan bir HTML sayfası üretir (dış kaynak yok).
- Tabloda kelime, anlam, örnek cümle ve istatistik.
- Sayfadaki arama kutusu satırları yazarken süzer.
- Telefon (375px) ve masaüstü (1280px) genişliğinde okunaklıdır.
- Kullanıcının yazdığı metin HTML olarak kaçırılır (`<script>` düz metin görünür).

## Depolama

- Varsayılan dosya: `~/.kelime-defteri.json`. `KELIME_DOSYA` ortam değişkeni
  başka bir dosya gösterir (testler bunu kullanır).
- Dosya yoksa defter boştur.
- Yazma atomiktir: geçici dosyaya yazılıp yeniden adlandırılır.
- Bozuk JSON: `Defter dosyası okunamadı: <yol>` hatası, çıkış kodu 1, dosyaya
  dokunulmaz.

## Belgeler

- README: kurulum, her komut için bir örnek, `KELIME_DOSYA` açıklaması.
