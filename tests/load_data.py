import pandas as pd

def load_and_inspect():
    print("Loading HTTP payloads...")
    
    # Load the CSV file
    # (Assuming we have a file called normal_traffic.csv in the data folder)
    df = pd.read_csv('../data/normal_traffic.csv')
    
    # Print how many rows we have
    requests = len(df)
    print(f"Total requests loaded: {requests}")
    
    # Print the first 5 HTTP requests just to see what they look like
    print(f"\nFirst {requests} payloads:")
    print(df['payload'][0])

if __name__ == "__main__":
    load_and_inspect()

