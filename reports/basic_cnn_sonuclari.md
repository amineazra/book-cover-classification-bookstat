
# Basic CNN – Eğitim ve Test Sonuçları

## 1. Model Hakkında

BookCover30 veri seti üzerinde 30 farklı kitap kategorisini sınıflandırmak amacıyla temel bir CNN modeli geliştirilmiştir.

Model, diğer derin öğrenme mimarileriyle karşılaştırma yapmak için başlangıç modeli (baseline) olarak kullanılmıştır.

Model özellikleri:
- Mimari: 3 evrişim bloğu, Adaptive Average Pooling ve sınıflandırma katmanı
- Parametre sayısı: 97.118
- Kayıp fonksiyonu: CrossEntropyLoss
- Optimizasyon: AdamW
- Öğrenme oranı: 0.001
- Batch size: 32
- Eğitim süresi: 20 epoch

## 2. Kullanılan Veri Seti

BookCover30 toplam 57.000 görüntü ve 30 dengeli kategoriden oluşmaktadır.

| Veri Kümesi | Görüntü Sayısı |
|---|---:|
| Eğitim | 41.040 |
| Doğrulama | 10.260 |
| Test | 5.700 |

Görüntüler 224×224 boyutunda RGB formatındadır. Eğitim sırasında normalizasyon ve hafif veri artırma işlemleri uygulanmıştır.

## 3. Eğitim Sonuçları

Model 20 epoch boyunca eğitilmiştir. En yüksek doğrulama Macro-F1 değeri 20. epoch'ta elde edilmiştir.

| Metrik | Sonuç |
|---|---:|
| Training Accuracy | %19,19 |
| Validation Accuracy | %20,12 |
| Validation Macro-F1 | %18,40 |
| Validation Top-5 Accuracy | %50,71 |
| Validation Loss | 2,8859 |

Eğitim boyunca kayıp değerleri genel olarak azalmış, doğruluk değerleri artmıştır. Belirgin bir aşırı öğrenme gözlemlenmemiştir.

### Eğitim Grafikleri

![Basic CNN Eğitim Grafikleri](basic_cnn_learning_curves.png)

## 4. Test Sonuçları

En iyi model ağırlıkları kullanılarak 5.700 görüntülük test kümesinde değerlendirme yapılmıştır.

| Metrik | Sonuç |
|---|---:|
| Accuracy | %20,49 |
| Macro-Precision | %19,32 |
| Macro-Recall | %20,49 |
| Macro-F1 | %18,70 |
| Top-5 Accuracy | %51,12 |

### Confusion Matrix

![Basic CNN Confusion Matrix](basic_cnn_confusion_matrix.png)

Model bazı kategorilerde diğerlerine göre daha başarılı olmuştur. Örneğin 28 numaralı kategoride 190 görüntünün 106'sı doğru sınıflandırılırken, 19 numaralı kategoride doğru tahmin yapılamamıştır.

## 5. Genel Değerlendirme

Basic CNN modeli veri setinden öğrenme gerçekleştirmiş, ancak sınıflandırma başarısı sınırlı kalmıştır.

Bu sonuçlar sonraki modellerle yapılacak karşılaştırmalar için başlangıç değeri olarak kullanılacaktır.

Bir sonraki aşamada ResNet50 modeli transfer learning yöntemiyle eğitilecek ve aynı veri seti üzerinde değerlendirilecektir.
