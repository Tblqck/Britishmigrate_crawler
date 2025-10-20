import pandas as pd

def clean_exact_duplicates(input_path, output_path):
    try:
        try:
            df = pd.read_csv(input_path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            print("⚠️ UTF-8 decode failed in dedup, retrying with latin1...")
            df = pd.read_csv(input_path, encoding="latin1")

        before = len(df)
        df = df.drop_duplicates()
        after = len(df)

        print(f"🧹 Removed {before - after} duplicate rows.")

        # Always save back as UTF-8 (clean, portable)
        df.to_csv(output_path, index=False, encoding="utf-8-sig")

    except Exception as e:
        print(f"❌ Error cleaning duplicates: {e}")
