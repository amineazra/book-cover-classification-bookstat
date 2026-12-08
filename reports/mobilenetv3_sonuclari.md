
# MobileNetV3-Large – Eğitim ve Test Sonuçları

## 1. Model Hakkında

BookCover30 veri setindeki 30 kitap kategorisini
sınıflandırmak için MobileNetV3-Large kullanılmıştır.

ImageNet üzerinde eğitilmiş ağırlıklardan
yararlanılarak transfer learning uygulanmıştır.

Eğitim iki aşamada gerçekleştirilmiştir:
- Feature Extraction: 2 epoch
- Fine-tuning: 6 epoch

Fine-tuning sırasında son iki özellik çıkarma
modülü ve sınıflandırıcı eğitilmiştir.

Toplam parametre sayısı: 4.240.462

## 2. Veri Seti

| Veri Kümesi | Görüntü Sayısı |
|---|---:|
| Eğitim | 41.040 |
| Doğrulama | 10.260 |
| Test | 5.700 |

Eğitimde veri artırma ve ImageNet normalizasyonu
uygulanmıştır.

## 3. Eğitim Sonuçları

En yüksek doğrulama Macro-F1 değeri
fine-tuning aşamasının 3. epoch'unda elde edilmiştir.

| Metrik | Sonuç |
|---|---:|
| Training Accuracy | %34,92 |
| Validation Accuracy | %28,19 |
| Validation Macro-F1 | %27,54 |
| Validation Top-5 | %60,02 |
| Validation Loss | 2,5988 |

Sonraki epoch'larda eğitim başarısı artarken
doğrulama performansı düşmüştür. Bu nedenle
3. epoch checkpoint'i seçilmiştir.

![Eğitim Grafikleri](mobilenetv3_learning_curves.png)

## 4. Test Sonuçları

En iyi checkpoint, 5.700 test görüntüsüyle
değerlendirilmiştir.

| Metrik | Sonuç |
|---|---:|
| Accuracy | %26,98 |
| Macro-Precision | %26,78 |
| Macro-Recall | %26,98 |
| Macro-F1 | %26,40 |
| Top-5 Accuracy | %58,79 |

![Confusion Matrix](mobilenetv3_confusion_matrix.png)

## 5. Model Karşılaştırması

| Model | Accuracy | Macro-F1 | Top-5 |
|---|---:|---:|---:|
| Basic CNN | %20,49 | %18,70 | %51,12 |
| ResNet50 | %28,49 | %27,91 | %60,88 |
| EfficientNet-B0 | %27,70 | %26,58 | %59,12 |
| MobileNetV3-Large | %26,98 | %26,40 | %58,79 |

## 6. Genel Değerlendirme

MobileNetV3-Large, Basic CNN'den daha yüksek
başarı elde etmiştir.

ResNet50 ve EfficientNet-B0'ın gerisinde kalmıştır.
Bununla birlikte daha az parametre içermesi nedeniyle
model verimliliği karşılaştırmasına dahil edilmiştir.

Çıkarım süreleri henüz ölçülmemiştir.
