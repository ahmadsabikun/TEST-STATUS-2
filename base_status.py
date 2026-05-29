import pandas as pd
import numpy as np
import os
import sys

OUTPUT_FILE = "outputs/BASE_STATUS_HASIL.xlsx"

class DataProcessingError(Exception):
    """Custom exception untuk data processing errors"""
    pass

def time_to_minutes(t):
    try:
        if pd.isna(t):
            return None
        if hasattr(t, "hour"):
            h, m = t.hour, t.minute
        else:
            txt = str(t).strip()
            if ":" not in txt:
                raise ValueError(f"Format waktu tidak valid: {txt}")
            h, m = int(txt[:2]), int(txt[3:5])
        total = h * 60 + m
        return 1440 if total == 0 else total
    except Exception as e:
        raise DataProcessingError(f"Error konversi waktu '{t}': {str(e)}")

def minutes_to_time(minutes):
    if minutes == 1440:
        return "00:00:00"
    return f"{minutes // 60:02d}:{minutes % 60:02d}:00"

def calc_hour(start, end):
    return round((end - start) / 60, 6)


# ✅ Semua logika dibungkus dalam fungsi, menerima input_path
def process_file(input_path: str):
    try:
        # ✅ Validasi file path
        if not os.path.exists(input_path):
            raise DataProcessingError(f"File tidak ditemukan: {input_path}")

        # ✅ Path dinamis dari parameter, bukan hardcode
        excel_file = pd.ExcelFile(input_path)
        
        # ✅ Validasi sheet yang ada
        required_sheets = ["MASTER STATUS", "KOMDIS"]
        for sheet in required_sheets:
            if sheet not in excel_file.sheet_names:
                raise DataProcessingError(
                    f"Sheet '{sheet}' tidak ditemukan. Sheet yang tersedia: {excel_file.sheet_names}"
                )
        
        master = pd.read_excel(input_path, sheet_name="MASTER STATUS")
        komdis = pd.read_excel(input_path, sheet_name="KOMDIS")
        
        # ✅ Validasi kolom penting di master
        required_master_cols = ["Awal", "Akhir"]
        for col in required_master_cols:
            if col not in master.columns:
                raise DataProcessingError(f"Kolom '{col}' tidak ditemukan di MASTER STATUS")
        
        # ✅ Validasi kolom penting di komdis
        required_komdis_cols = ["Awal", "Akhir", "Date", "Code Unit", "Shift", "Item Category"]
        for col in required_komdis_cols:
            if col not in komdis.columns:
                raise DataProcessingError(f"Kolom '{col}' tidak ditemukan di KOMDIS")
        
        print(f"✅ File loaded: {input_path}")
        print(f"   MASTER STATUS: {len(master)} rows")
        print(f"   KOMDIS: {len(komdis)} rows")

        # AUTO FILL AKHIR KOMDIS KOSONG
        for idx, row in komdis.iterrows():
            if pd.isna(row["Akhir"]):
                try:
                    awal = row["Awal"]
                    if hasattr(awal, "hour"):
                        total = awal.hour * 60 + awal.minute
                    else:
                        txt = str(awal).strip()
                        if ":" not in txt:
                            raise ValueError(f"Format waktu tidak valid: {txt}")
                        h, m = map(int, txt[:5].split(":"))
                        total = h * 60 + m
                    total += 60
                    if total >= 1440:
                        total -= 1440
                    komdis.at[idx, "Akhir"] = f"{total // 60:02d}:{total % 60:02d}:00"
                except Exception as e:
                    raise DataProcessingError(f"Error auto-fill KOMDIS row {idx}: {str(e)}")

        # NORMALISASI
        try:
            master["m_start"] = master["Awal"].apply(time_to_minutes)
            master["m_end"]   = master["Akhir"].apply(time_to_minutes)
            komdis["k_start"] = komdis["Awal"].apply(time_to_minutes)
            komdis["k_end"]   = komdis["Akhir"].apply(time_to_minutes)
        except DataProcessingError as e:
            raise
        except Exception as e:
            raise DataProcessingError(f"Error saat normalisasi waktu: {str(e)}")

        # HAPUS DUPLIKAT KOMDIS
        komdis = komdis.drop_duplicates(
            subset=["Date", "Code Unit", "Shift", "k_start", "k_end", "Item Category"]
        )

        # PROSES SPLIT
        hasil = []
        group_cols = ["Date", "Code Unit", "Shift"]

        for key, master_group in master.groupby(group_cols):
            komdis_group = komdis[
                (komdis["Date"] == key[0]) &
                (komdis["Code Unit"] == key[1]) &
                (komdis["Shift"] == key[2])
            ].copy().sort_values("k_start")

            for _, m in master_group.iterrows():
                try:
                    m_start, m_end = m["m_start"], m["m_end"]
                    
                    # ✅ Validasi nilai time
                    if pd.isna(m_start) or pd.isna(m_end):
                        print(f"⚠️  Warning: Waktu kosong di master, melewati")
                        hasil.append(m.copy())
                        continue
                    
                    inside = komdis_group[
                        (komdis_group["k_start"] >= m_start) &
                        (komdis_group["k_end"] <= m_end)
                    ].copy()

                    if len(inside) == 0:
                        hasil.append(m.copy())
                        continue

                    current = m_start
                    for _, k in inside.iterrows():
                        ks, ke = k["k_start"], k["k_end"]
                        if current < ks:
                            row_before = m.copy()
                            row_before["Awal"] = minutes_to_time(current)
                            row_before["Akhir"] = minutes_to_time(ks)
                            row_before["Jam"] = calc_hour(current, ks)
                            hasil.append(row_before)

                        row_k = k.copy()
                        row_k["Awal"] = minutes_to_time(ks)
                        row_k["Akhir"] = minutes_to_time(ke)
                        row_k["Jam"] = calc_hour(ks, ke)
                        hasil.append(row_k)
                        current = ke

                    if current < m_end:
                        row_after = m.copy()
                        row_after["Awal"] = minutes_to_time(current)
                        row_after["Akhir"] = minutes_to_time(m_end)
                        row_after["Jam"] = calc_hour(current, m_end)
                        hasil.append(row_after)
                except Exception as e:
                    raise DataProcessingError(f"Error split data: {str(e)}")

        # DATAFRAME & BERSIHKAN KOLOM BANTU
        final_df = pd.DataFrame(hasil)
        
        if len(final_df) == 0:
            raise DataProcessingError("Hasil processing kosong!")
        
        for c in ["m_start", "m_end", "k_start", "k_end"]:
            if c in final_df.columns:
                final_df.drop(columns=c, inplace=True)

        # SORTING & RESET INDEX
        sort_cols = ["Date", "Shift", "Code Unit"]
        available_sort_cols = [col for col in sort_cols if col in final_df.columns]
        
        if "Awal" in final_df.columns:
            final_df["sort_time"] = final_df["Awal"].astype(str).str[:5]
            available_sort_cols.append("sort_time")
        
        if available_sort_cols:
            final_df = final_df.sort_values(by=available_sort_cols)
        
        if "sort_time" in final_df.columns:
            final_df.drop(columns="sort_time", inplace=True)
        
        final_df.reset_index(drop=True, inplace=True)

        # ✅ Output ke folder outputs
        os.makedirs("outputs", exist_ok=True)
        with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
            final_df.to_excel(writer, sheet_name="BASE STATUS", index=False)

        print(f"✅ SELESAI: {OUTPUT_FILE} ({len(final_df)} rows)")
        return True
    
    except DataProcessingError as e:
        print(f"❌ DATA ERROR: {str(e)}", file=sys.stderr)
        raise
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {str(e)}", file=sys.stderr)
        raise DataProcessingError(f"Unexpected error: {str(e)}")