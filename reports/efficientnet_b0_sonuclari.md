
# EfficientNet-B0 – Eğitim ve Test Sonuçları

## 1. Model Hakkında

BookCover30 veri seti üzerinde 30 kitap kategorisini
sınıflandırmak için EfficientNet-B0 modeli eğitilmiştir.

Model, ImageNet üzerinde önceden eğitilmiş ağırlıklar
kullanılarak iki aşamada eğitilmiştir:

- Feature Extraction: 2 epoch
- Fine-tuning: 6 epoch

Modelin son iki özellik çıkarma bloğu ve sınıflandırma
katmanı fine-tuning aşamasında eğitilmiştir.

Kayıp fonksiyonu CrossEntropyLoss, optimizasyon
algoritması AdamW'dir. Fine-tuning sırasında mixed
precision kullanılmıştır.

Toplam parametre sayısı: 4.045.978

## 2. Veri Seti

BookCover30 veri seti kullanılmıştır.

| Veri Kümesi | Görüntü Sayısı |
|---|---:|
| Eğitim | 41.040 |
| Doğrulama | 10.260 |
| Test | 5.700 |

Görüntülere normalizasyon, eğitim aşamasında ise
hafif veri artırma işlemleri uygulanmıştır.

## 3. Eğitim Sonuçları

En yüksek doğrulama Macro-F1 değeri
fine-tuning aşamasının 5. epoch'unda elde edilmiştir.

| Metrik | Sonuç |
|---|---:|
| Training Accuracy | %36,31 |
| Validation Accuracy | %28,84 |
| Validation Macro-F1 | %27,56 |
| Validation Top-5 | %60,16 |
| Validation Loss | 2,5760 |

Altıncı fine-tuning epoch'unda doğrulama
performansı hafif düştüğünden en iyi checkpoint
olarak 5. epoch seçilmiştir.

![Eğitim Grafikleri](efficientnet_b0_learning_curves.png)

## 4. Test Sonuçları

En iyi checkpoint kullanılarak 5.700 test
görüntüsü üzerinde değerlendirme yapılmıştır.

| Metrik | Sonuç |
|---|---:|
| Accuracy | %27,70 |
| Macro-Precision | %26,39 |
| Macro-Recall | %27,70 |
| Macro-F1 | %26,58 |
| Top-5 Accuracy | %59,12 |

![Confusion Matrix](efficientnet_b0_confusion_matrix.png)

## 5. Model Karşılaştırması

| Model | Accuracy | Macro-F1 | Top-5 |
|---|---:|---:|---:|
| Basic CNN | %20,49 | %18,70 | %51,12 |
| ResNet50 | %28,49 | %27,91 | %60,88 |
| EfficientNet-B0 | %27,70 | %26,58 | %59,12 |

## 6. Genel Değerlendirme

EfficientNet-B0, Basic CNN'den daha yüksek
sınıflandırma başarısı elde etmiştir.

ResNet50'ye göre biraz daha düşük doğruluk
elde etmesine rağmen daha az parametre içermesi,
model verimliliği açısından değerlendirilmesini
önemli hâle getirmektedir.

Sonraki aşamada MobileNetV3-Large modeli
eğitilerek karşılaştırmaya dahil edilecektir.
