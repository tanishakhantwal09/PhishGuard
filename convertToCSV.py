import pandas as pd

# Load Excel file
df = pd.read_excel("dataset_phishing.xlsx")  # Replace with your filename

# Save as CSV
df.to_csv("dataset_phishing.csv", index=False)

print("✅ Conversion complete. Saved as 'dataset_phishing.csv'")
