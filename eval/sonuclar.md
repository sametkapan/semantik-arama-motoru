# Değerlendirme Sonuçları

- Yöntem: `intfloat/multilingual-e5-small`
- Belge sayısı: 10, parça sayısı: 43
- Sorgu sayısı: 20 (16 cevaplı, 4 cevapsız)
- Belge yükleme süresi (ortalama): 123 ms

## Sıralama kalitesi (filtre kapalı, top_k=5)

| Metrik | Değer |
|---|---|
| Hit@1 | 81% |
| Hit@3 | 94% |
| MRR | 0.867 |

## İlgililik filtresi (min_score=0.82, relative_margin=0.05)

| Metrik | Değer |
|---|---|
| Duyarlılık (cevaplı sorularda doğru belge gösterildi) | 88% |
| Reddetme (cevapsız sorularda 'sonuç yok' dendi) | 100% |
| Kesinlik (gösterilen sonuçların doğru belgeden olması) | 82% |

## Yanıt süresi (100 ölçüm)

| p50 | p95 | en yüksek |
|---|---|---|
| 11.7 ms | 13.0 ms | 13.4 ms |

## Eşik taraması (en iyi 8 kombinasyon)

| min_score | relative_margin | Duyarlılık | Reddetme | Kesinlik |
|---|---|---|---|---|
| 0.82 | 0.01 | 88% | 100% | 85% |
| 0.82 | 0.06 | 88% | 100% | 82% |
| 0.82 | 0.07 | 88% | 100% | 82% |
| 0.82 | 0.08 | 88% | 100% | 82% |
| 0.82 | 0.09 | 88% | 100% | 82% |
| 0.82 | 0.10 | 88% | 100% | 82% |
| 0.82 | 0.03 | 88% | 100% | 82% |
| 0.82 | 0.04 | 88% | 100% | 82% |

## Sorgu bazında sonuçlar

| Kimlik | Sorgu | Beklenen | 1. sonuç (skor) | Sıra | Filtre sonrası |
|---|---|---|---|---|---|
| S01 | araç fiyatları neden bu kadar yükseldi | otomobil_piyasasi.txt | otomobil_piyasasi.txt (0.880) | 1 | 2 sonuç |
| S02 | elektrikli arabaların avantajları nelerdir | otomobil_piyasasi.txt | otomobil_piyasasi.txt (0.847) | 1 | 1 sonuç |
| S03 | kalp sağlığı için haftada ne kadar spor yapmalıyım | saglikli_yasam.txt | saglikli_yasam.txt (0.888) | 1 | 1 sonuç |
| S04 | kızıl renkte görünen gezegen hangisi | gunes_sistemi.md | gunes_sistemi.md (0.852) | 1 | 2 sonuç |
| S05 | halkalarıyla ünlü gök cismi | gunes_sistemi.md | kara_delik.txt (0.837) | 3 | 2 sonuç |
| S06 | çorbayı nasıl pürüzsüz kıvama getiririm | mercimek_corbasi.txt | mercimek_corbasi.txt (0.844) | 1 | 1 sonuç |
| S07 | hesabım ele geçirilmesin diye ne yapmalıyım | parola_guvenligi.docx | parola_guvenligi.docx (0.844) | 1 | 2 sonuç |
| S08 | sahte mail ile şifre çalma dolandırıcılığı | parola_guvenligi.docx | parola_guvenligi.docx (0.848) | 1 | 2 sonuç |
| S09 | esen havadan elektrik nasıl üretilir | yenilenebilir_enerji.pdf | fotosentez.txt (0.839) | 3 | 5 sonuç |
| S10 | evlerin çatısına konan sistemler | yenilenebilir_enerji.pdf | parola_guvenligi.docx (0.811) | 5 | sonuç yok |
| S11 | bitkiler havaya oksijeni nasıl verir | fotosentez.txt | fotosentez.txt (0.875) | 1 | 5 sonuç |
| S12 | yaprakların besin üretimini hangi koşullar hızlandırır | fotosentez.txt | fotosentez.txt (0.826) | 1 | 2 sonuç |
| S13 | yer sarsıntısının büyüklüğü nasıl ölçülür | deprem.txt | deprem.txt (0.850) | 1 | 4 sonuç |
| S14 | denizde oluşan dev dalgalar kıyıyı nasıl vurur | deprem.txt | deprem.txt (0.837) | 1 | 3 sonuç |
| S15 | ışığın bile kaçamadığı uzay cisimleri | kara_delik.txt | kara_delik.txt (0.858) | 1 | 5 sonuç |
| S16 | altmış dört kareli tahtada oynanan oyunun taşları | satranc.txt | satranc.txt (0.846) | 1 | 1 sonuç |
| S17 | yarın İstanbul'da yağmur yağacak mı | (cevapsız) | deprem.txt (0.798) | – | sonuç yok |
| S18 | en iyi akıllı telefon hangisi | (cevapsız) | otomobil_piyasasi.txt (0.797) | – | sonuç yok |
| S19 | futbolda ofsayt kuralı nedir | (cevapsız) | parola_guvenligi.docx (0.799) | – | sonuç yok |
| S20 | pizza hamuru nasıl açılır | (cevapsız) | parola_guvenligi.docx (0.812) | – | sonuç yok |
