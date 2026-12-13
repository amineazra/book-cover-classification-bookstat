Goodreads – Dış Değerlendirme Sonuçları
1. Amaç ve Veri Seti
BookCover30 üzerinde eğitilen beş modelin, farklı kaynaktan gelen kitap kapaklarında nasıl tahmin yaptığı incelenmiştir. İkinci veri kaynağı olarak Goodreads Best Books Ever (v1.0.0) kullanılmıştır.

Goodreads metadata dosyasında 52.478 kayıt bulunmaktadır. Kapak bağlantıları kullanılarak 51.870 görüntü indirilmiştir. BookCover30 ile önceden belirlenen kategori eşleştirme kuralları sonucunda üç kategori için toplam 12.645 aday kapak seçilmiştir.
BookCover30 etiketi	Aday kategori	Görüntü sayısı
17	Mystery, Thriller & Suspense	3.326
22	Romance	5.494
24	Science Fiction & Fantasy	3.825
Toplam		12.645


2. Yöntem
- Basic CNN, ResNet50, EfficientNet-B0, MobileNetV3-Large ve MLP modellerinin BookCover30'da eğitilmiş en iyi checkpoint'leri kullanılmıştır.
- Goodreads üzerinde yeni eğitim veya fine-tuning yapılmamıştır.
- Görüntüler RGB biçimine dönüştürülmüş, 224×224 boyutuna getirilmiş ve ImageNet ortalama/standart sapma değerleriyle normalize edilmiştir.
- Modellerin 30 sınıflı çıktıları korunmuş, tahminler Goodreads türlerinden otomatik türetilen üç aday etiketle karşılaştırılmıştır.
- Başlık bazlı basit örtüşme taramasında 445 aday kayıt işaretlenmiştir. Bu kayıtlar kesin mükerrer sayılmamış; ayrıca 12.200 işaretlenmeyen kaydın sonuçları hesaplanmıştır. Başlık taraması tam bir veri sızıntısı denetimi değildir.
Goodreads etiketleri BookCover30'un tek etiketli sınıf sistemiyle birebir eşdeğer değildir. Bu nedenle aşağıdaki değerler kesin test doğruluğu değil, zayıf etiketli uyuşma ölçümleridir.
3. Goodreads Genel Sonuçları
Model	Aday etiketle Top-1 uyuşması	Üç sınıfa göre dengeli Top-1	Aday etiketin Top-5'te bulunması
EfficientNet-B0	%36,38	%36,61	%61,53
ResNet50	%33,21	%32,86	%60,93
MobileNetV3-Large	%31,74	%32,07	%57,77
Basic CNN	%31,56	%31,85	%59,88
MLP	%25,41	%27,89	%77,50


Dengeli Top-1, üç aday kategorinin ayrı ayrı hesaplanan uyuşma oranlarının aritmetik ortalamasıdır. Kategori sayıları farklı olduğundan genel orandan farklı olabilir.
Kategori bazlı Top-1 uyuşması
Model	Mystery / Thriller	Romance	Science Fiction / Fantasy
Basic CNN	%44,86	%33,56	%17,12
ResNet50	%35,81	%36,42	%26,35
EfficientNet-B0	%43,45	%36,91	%29,46
MobileNetV3-Large	%40,80	%32,18	%23,24
MLP	%1,14	%1,11	%81,41


MLP, 12.645 görüntünün 9.534'ünde 24 numaralı sınıfı ilk sırada tahmin etmiştir. Bu belirgin sınıf yanlılığı nedeniyle MLP'nin yüksek Top-5 oranı güçlü bir genel sınıflandırma başarısı olarak yorumlanmamıştır.

4. BookCover30 ile Ortak Üç Kategori Karşılaştırması
BookCover30'un test bölümündeki 17, 22 ve 24 numaralı sınıflardan 570 görüntü alınmış; 30 sınıflı tahminler değiştirilmeden sonuçlar karşılaştırılmıştır.
Model	BookCover30 dengeli Top-1 (gerçek etiket)	Goodreads dengeli Top-1 (aday etiket)
Basic CNN	%39,82	%31,85
ResNet50	%41,58	%32,86
EfficientNet-B0	%40,88	%36,61
MobileNetV3-Large	%39,47	%32,07
MLP	%29,65	%27,89


BookCover30'da bu üç sınıfta en yüksek oranı ResNet50, Goodreads'in otomatik eşleştirilmiş etiketlerinde ise EfficientNet-B0 elde etmiştir. Etiket kaynakları ve etiket güvenilirliği farklı olduğu için tablodaki farklar doğrudan genelleme kaybı olarak yorumlanamaz. Bu üç sınıftaki değerler, BookCover30'un 30 sınıflı genel test doğruluğuyla da karıştırılmamalıdır.
5. Etiket Doğrulama ve Sınırlılıklar
- Olası başlık örtüşmesi işaretlenmeyen kayıtlardan, her aday kategoriden 50 olmak üzere 150 kitap manuel kontrol için seçilmiştir.
- Bu 150 kaydın seçimi tamamlanmıştır; etiketlerinin doğrulaması henüz tamamlanmamıştır.
- Goodreads'te bir kitap birden fazla türe ait olabilir. Otomatik tek etiket ataması gürültü içerebilir.
- Kitapların aynı veya farklı baskılarının iki veri setinde bulunması yalnızca başlık karşılaştırmasıyla kesin olarak dışlanamaz.
- weak_macro_f1 yalnızca üç hedef etiketi kullandığından BookCover30'un 30 sınıflı Macro-F1 değeriyle eşdeğer değildir.
- Çalışma, Goodreads üzerinde doğrulanmış 12.645 kitaplık bağımsız bir test kümesi elde edildiği iddiasında bulunmamaktadır.
6. Sonuç ve Sonraki Adım
Beş model 12.645 Goodreads kapak görüntüsüne uygulanmış ve otomatik oluşturulan aday etiketlerle karşılaştırılmıştır. EfficientNet-B0, genel ve kategori dengeli Top-1 uyuşmasında öne çıkmıştır. Sonuçlar farklı veri kaynaklarındaki model davranışını gösteren keşifsel bulgular olarak değerlendirilmiştir.

Sonraki aşamada 150 kitaplık örneğin metadata ve gerekirse güvenilir katalog kayıtları üzerinden kontrol edilmesi, ardından bulguların rapora eklenmesi planlanmaktadır. BookStat prototipinde ise mevcut Google Books/Open Library arama altyapısından yararlanılarak OCR ile başlık/yazar çıkarma + katalog eşleştirme + görüntüden kategori önerisi akışı denenebilir.
7. İlgili Çıktı Dosyaları
- goodreads_weak_label_summary.csv
- goodreads_balanced_summary.csv
- goodreads_category_analysis.csv
- cross_dataset_comparison.csv
- cross_dataset_category_comparison.csv
- goodreads_weak_label_comparison.png
- goodreads_<model>_predictions.csv (beş model için ayrı dosyalar)
- data/processed/goodreads_label_review_150.csv (manuel inceleme adayları; veri paylaşım politikasına göre yerelde tutulabilir)
Veri kaynağı: Goodreads Best Books Ever Dataset v1.0.0, https://zenodo.org/records/4265096. BookCover30, https://github.com/uchidalab/book-dataset/tree/master/Task1.