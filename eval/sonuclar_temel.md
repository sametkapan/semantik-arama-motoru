# Değerlendirme Sonuçları

- Yöntem: `temel: kelime sayımı (bag-of-words)`
- Belge sayısı: 10, parça sayısı: 43
- Sorgu sayısı: 20 (16 cevaplı, 4 cevapsız)
- Belge yükleme süresi (ortalama): 32 ms

## Sıralama kalitesi (filtre kapalı, top_k=5)

| Metrik | Değer |
|---|---|
| Hit@1 | 25% |
| Hit@3 | 50% |
| MRR | 0.379 |

## İlgililik filtresi (min_score=0.8, relative_margin=0.05)

| Metrik | Değer |
|---|---|
| Duyarlılık (cevaplı sorularda doğru belge gösterildi) | 0% |
| Reddetme (cevapsız sorularda 'sonuç yok' dendi) | 100% |
| Kesinlik (gösterilen sonuçların doğru belgeden olması) | 0% |

## Yanıt süresi (100 ölçüm)

| p50 | p95 | en yüksek |
|---|---|---|
| 1.5 ms | 1.7 ms | 1.9 ms |

## Eşik taraması (en iyi 8 kombinasyon)

| min_score | relative_margin | Duyarlılık | Reddetme | Kesinlik |
|---|---|---|---|---|
| 0.88 | 0.01 | 0% | 100% | 0% |
| 0.88 | 0.02 | 0% | 100% | 0% |
| 0.88 | 0.03 | 0% | 100% | 0% |
| 0.88 | 0.04 | 0% | 100% | 0% |
| 0.88 | 0.05 | 0% | 100% | 0% |
| 0.88 | 0.06 | 0% | 100% | 0% |
| 0.88 | 0.07 | 0% | 100% | 0% |
| 0.88 | 0.08 | 0% | 100% | 0% |

## Sorgu bazında sonuçlar

| Kimlik | Sorgu | Beklenen | 1. sonuç (skor) | Sıra | Filtre sonrası |
|---|---|---|---|---|---|
| S01 | araç fiyatları neden bu kadar yükseldi | otomobil_piyasasi.txt | deprem.txt (0.238) | 2 | sonuç yok |
| S02 | elektrikli arabaların avantajları nelerdir | otomobil_piyasasi.txt | deprem.txt (0.172) | 3 | sonuç yok |
| S03 | kalp sağlığı için haftada ne kadar spor yapmalıyım | saglikli_yasam.txt | saglikli_yasam.txt (0.290) | 1 | sonuç yok |
| S04 | kızıl renkte görünen gezegen hangisi | gunes_sistemi.md | gunes_sistemi.md (0.236) | 1 | sonuç yok |
| S05 | halkalarıyla ünlü gök cismi | gunes_sistemi.md | fotosentez.txt (0.152) | ilk 5 dışı | sonuç yok |
| S06 | çorbayı nasıl pürüzsüz kıvama getiririm | mercimek_corbasi.txt | fotosentez.txt (0.205) | ilk 5 dışı | sonuç yok |
| S07 | hesabım ele geçirilmesin diye ne yapmalıyım | parola_guvenligi.docx | fotosentez.txt (0.180) | 5 | sonuç yok |
| S08 | sahte mail ile şifre çalma dolandırıcılığı | parola_guvenligi.docx | deprem.txt (0.278) | ilk 5 dışı | sonuç yok |
| S09 | esen havadan elektrik nasıl üretilir | yenilenebilir_enerji.pdf | fotosentez.txt (0.205) | ilk 5 dışı | sonuç yok |
| S10 | evlerin çatısına konan sistemler | yenilenebilir_enerji.pdf | fotosentez.txt (0.228) | ilk 5 dışı | sonuç yok |
| S11 | bitkiler havaya oksijeni nasıl verir | fotosentez.txt | fotosentez.txt (0.255) | 1 | sonuç yok |
| S12 | yaprakların besin üretimini hangi koşullar hızlandırır | fotosentez.txt | deprem.txt (0.204) | 5 | sonuç yok |
| S13 | yer sarsıntısının büyüklüğü nasıl ölçülür | deprem.txt | yenilenebilir_enerji.pdf (0.256) | 2 | sonuç yok |
| S14 | denizde oluşan dev dalgalar kıyıyı nasıl vurur | deprem.txt | kara_delik.txt (0.325) | ilk 5 dışı | sonuç yok |
| S15 | ışığın bile kaçamadığı uzay cisimleri | kara_delik.txt | kara_delik.txt (0.155) | 1 | sonuç yok |
| S16 | altmış dört kareli tahtada oynanan oyunun taşları | satranc.txt | saglikli_yasam.txt (0.241) | 3 | sonuç yok |
| S17 | yarın İstanbul'da yağmur yağacak mı | (cevapsız) | kara_delik.txt (0.314) | – | sonuç yok |
| S18 | en iyi akıllı telefon hangisi | (cevapsız) | deprem.txt (0.205) | – | sonuç yok |
| S19 | futbolda ofsayt kuralı nedir | (cevapsız) | deprem.txt (0.280) | – | sonuç yok |
| S20 | pizza hamuru nasıl açılır | (cevapsız) | deprem.txt (0.138) | – | sonuç yok |
