import pandas as pd

df = pd.read_csv('api/data/GHGRP.csv')
print('Years:', sorted(df['Reference Year / Année de référence'].unique()))
print('Total rows:', len(df))
print('Facilities:', df['GHGRP ID No. / No d\'identification du PDGES'].nunique())
print('\nSample emission sources:')
print(df['Emission Source / Source d\'emission'].value_counts().head(10))

