
import pandas as pd
from analysis.profiler import profile_dataset

# Sample dataset
data = {
    "Name": ["Ayman", "Ali", "Sara", "Ayman"],
    "Age": [23, 25, None, 23],
    "Salary": [25000, 30000, 35000, 25000]
}

df = pd.DataFrame(data)

result = profile_dataset(df)

print(result)
