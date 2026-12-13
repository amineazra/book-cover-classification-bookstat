# MLP – Eğitim ve Test Sonuçları

## 1. Model Hakkında

BookCover30 veri seti üzerinde beşinci karşılaştırma modeli olarak MLP (Multi-Layer Perceptron) kullanılmıştır.

Modelde görüntüler 64×64 boyutuna indirgenerek düzleştirilmiş ve tam bağlantılı katmanlardan geçirilmiştir. CNN modellerinden farklı olarak evrişim katmanları kullanılmamıştır.

- Parametre sayısı: 1.583.198
- Kayıp fonksiyonu: CrossEntropyLoss
- Optimizasyon: AdamW
- Öğrenme oranı: 0.0005
- Batch size: 32
- En iyi checkpoint: 8. epoch

## 2. Veri Seti

Önceki modellerle aynı BookCover30 veri ayrımı kullanılmıştır.

| Veri Kümesi | Görüntü Sayısı |
|---|---:|
| Eğitim | 41.040 |
| Doğrulama | 10.260 |
| Test | 5.700 |

## 3. Eğitim ve Test Sonuçları

En iyi doğrulama Macro-F1 değeri 8. epoch'ta elde edilmiştir.

| Metrik | Sonuç |
|---|---:|
| Validation Accuracy | %6,18 |
| Validation Macro-F1 | %3,40 |
| Test Accuracy | %5,91 |
| Test Macro-Precision | %6,45 |
| Test Macro-Recall | %5,91 |
| Test Macro-F1 | %2,87 |
| Test Top-5 Accuracy | %23,00 |

### Confusion Matrix

![MLP Confusion Matrix](mlp_confusion_matrix.png)

## 4. Genel Değerlendirme

MLP modeli, CNN tabanlı modellere göre oldukça düşük sınıflandırma başarısı göstermiştir.

Bu sonuçta modelin evrişim katmanlarına sahip olmaması ve görüntü ayrıntılarının boyut azaltma sırasında kaybedilmesi etkili olmuş olabilir.

MLP, projede karşılaştırma modeli olarak kullanılmış ve ek iyileştirme yapılmadan mevcut sonuçlarıyla değerlendirmeye alınmıştır.