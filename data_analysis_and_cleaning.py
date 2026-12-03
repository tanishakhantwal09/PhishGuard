import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import re
from sklearn.preprocessing import LabelEncoder
from urllib.parse import urlparse

# Load dataset
df = pd.read_csv("dataset_phishing.csv")
original_shape = df.shape
print("\n🔍 Dataset Overview:")
print(df.info())

# Class distribution
print("\n📊 Class Distribution:")
print(df['status'].value_counts())
sns.countplot(data=df, x='status')
plt.title("Class Distribution")
plt.show()

# Check for nulls and duplicates
null_counts = df.isnull().sum()
duplicate_count = df.duplicated().sum()
print("\n🧹 Missing Values:")
print(null_counts)
print(f"\n🧼 Duplicate Rows Found: {duplicate_count}")

# Drop duplicates
df.drop_duplicates(inplace=True)

# Create columns to match model expectations
df['url_length'] = df['length_url']
df['hostname_length'] = df['length_hostname']
# Correct path_length extraction
df['path_length'] = df['url'].apply(lambda x: len(urlparse(x).path))
df['has_https'] = df['https_token']
df['has_ip'] = df['ip']
df['count_dots'] = df['nb_dots']
df['count_hyphens'] = df['nb_hyphens']
df['count_at'] = df['nb_at']
df['count_question'] = df['nb_qm']
df['count_equals'] = df['nb_eq']
df['count_percent'] = df['nb_percent']
df['count_digits'] = df['url'].apply(lambda x: sum(c.isdigit() for c in x))
df['count_special_chars'] = df['url'].apply(lambda x: sum(1 for c in x if not c.isalnum()))
df['uses_shortener'] = df['shortening_service']
df['domain_in_path'] = df['url'].apply(lambda x: 1 if x.split('/')[2] in x.split('/')[3:] else 0 if len(x.split('/')) > 3 else 0)

# Keep only relevant features
final_features = [
    'url_length', 'hostname_length', 'path_length', 'has_https', 'has_ip',
    'count_dots', 'count_hyphens', 'count_at', 'count_question',
    'count_equals', 'count_percent', 'count_digits', 'count_special_chars',
    'uses_shortener', 'domain_in_path', 'status'
]

df_reduced = df[final_features]

# Final summary
print("\n🧾 Final Summary of Dataset Cleaning:")
print(f"→ Original shape: {original_shape}")
print(f"→ Final shape: {df_reduced.shape}")
print(f"→ Duplicates removed: {duplicate_count}")
print(f"→ Missing values:\n{null_counts[null_counts > 0]}")

# Save cleaned dataset
df_reduced.to_csv("cleaned_dataset.csv", index=False)
print("\n✅ Cleaned dataset saved as 'cleaned_dataset.csv'")
