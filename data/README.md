# Данные для воспроизведения обучения

Для обучения нужны `train_processed.csv` и `test_processed.csv` из спринта 2.
Если они уже подготовлены на той же ВМ, выполните из корня проекта:

```bash
cp ~/mle_sprint2/data/{train_processed,test_processed}.csv data/
python -m services.ml_service.train data
```

CSV используются при обучении и проверке качества. В репозитории есть готовая модель для запуска сервиса.
