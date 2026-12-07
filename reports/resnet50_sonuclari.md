# ResNet50 – Eğitim ve Test Sonuçları

## 1. Model Hakkında

BookCover30 veri seti üzerinde kitap kapaklarını 30 kategoriye sınıflandırmak amacıyla ResNet50 modeli eğitilmiştir.

Modelde ImageNet üzerinde önceden eğitilmiş ağırlıklar kullanılmıştır. Eğitim iki aşamada gerçekleştirilmiştir:

- **Feature Extraction:** Modelin son sınıflandırma katmanı 2 epoch eğitilmiştir.
- **Fine-tuning:** Son residual blok (`layer4`) ve sınıflandırma katmanı 3 epoch eğitilmiştir.

Kayıp fonksiyonu olarak CrossEntropyLoss, optimizasyon algoritması olarak AdamW kullanılmıştır.

## 2. Veri Seti

Basic CNN ile aynı BookCover30 veri ayrımı kullanılmıştır.

| Veri Kümesi | Görüntü Sayısı |
|---|---:|
| Eğitim | 41.040 |
| Doğrulama | 10.260 |
| Test | 5.700 |

Görüntüler 224×224 RGB formatında işlenmiştir. Eğitim sırasında veri artırma ve normalizasyon uygulanmıştır.

## 3. Eğitim Sonuçları

Fine-tuning aşamasında en yüksek doğrulama Macro-F1 değeri 3. epoch'ta elde edilmiştir.

| Metrik | Sonuç |
|---|---:|
| Training Accuracy | %47,29 |
| Validation Accuracy | %29,55 |
| Validation Macro-F1 | %29,00 |
| Validation Top-5 | %61,51 |
| Validation Loss | 2,6548 |

Eğitim doğruluğu artmasına rağmen doğrulama kaybının yükselmesi, aşırı öğrenme ihtimaline işaret etmektedir. Modelin daha fazla eğitilmesi yerine en iyi doğrulama Macro-F1 değerine sahip checkpoint kullanılmıştır.

## 4. Test Sonuçları

En iyi fine-tuning checkpoint'i, 5.700 görüntülük test kümesinde değerlendirilmiştir.

| Metrik | Sonuç |
|---|---:|
| Accuracy | %28,49 |
| Macro-Precision | %28,14 |
| Macro-Recall | %28,49 |
| Macro-F1 | %27,91 |
| Top-5 Accuracy | %60,88 |

### Confusion Matrix

![ResNet50 Confusion Matrix](resnet50_confusion_matrix.png)

## 5. Basic CNN ile Karşılaştırma

| Metrik | Basic CNN | ResNet50 |
|---|---:|---:|
| Accuracy | %20,49 | %28,49 |
| Macro-F1 | %18,70 | %27,91 |
| Top-5 | %51,12 | %60,88 |

ResNet50, Basic CNN'e göre üç değerlendirme metriğinde de daha yüksek başarı elde etmiştir.

## 6. Genel Değerlendirme

ResNet50 modeli, önceden eğitilmiş ağırlıklar ve fine-tuning kullanılarak kitap kapağı sınıflandırmasında Basic CNN'den daha yüksek başarı sağlamıştır.

Bununla birlikte sınıflandırma performansı sınırlıdır. Sonraki aşamada EfficientNet-B0 ve MobileNetV3-Large modelleri aynı veri ayrımı kullanılarak değerlendirilecektir.