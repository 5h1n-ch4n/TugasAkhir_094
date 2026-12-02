# Pipeline machine learning

Tiga pipeline terpisah. Jalankan dari masing-masing subfolder dengan Python venv dashboard (`../dashboard/.venv`).

| Folder | Stasiun | Deskripsi |
|--------|---------|-----------|
| [cuaca-simulasi](cuaca-simulasi/README.md) | `AWS_TPST_01` | Data simulasi + SVM + upload Firebase |
| [cuaca-visual-crossing](cuaca-visual-crossing/README.md) | `AWS_TPST_VC` | Data cuaca riil Visual Crossing |
| [plts-offgrid](plts-offgrid/README.md) | — | Klasifikasi operasi PLTS (INA226) |

## Urutan umum (simulasi)

```powershell
cd ..\dashboard
.\.venv\Scripts\python.exe ..\pipelines\cuaca-simulasi\generate_data.py
cd ..\pipelines\cuaca-simulasi
..\dashboard\.venv\Scripts\python.exe preprocess.py
..\dashboard\.venv\Scripts\python.exe train_svm.py
..\dashboard\.venv\Scripts\python.exe predict.py
..\dashboard\.venv\Scripts\python.exe upload_to_firebase.py
```

Lihat [../docs/02-pipeline-firebase.md](../docs/02-pipeline-firebase.md).
