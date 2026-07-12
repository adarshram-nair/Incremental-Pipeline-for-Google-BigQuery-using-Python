#importing required packages and modules
import kaggle
import pandas as pd
import os

def main():

    #mention the kaggle dataset name
    movie_file_kaggle = "mohammedalsubaie/movies"

    #the name of the csv file that is downloaded (or going to be downloaded) from kaggle
    csv_file_name = "Movies.csv"

    #directory where the splitted movie files will be saved
    saving_dir = './movie_files'

    #check whether the main csv file (from Kaggle) exists in the working directory.
    if os.path.isfile(csv_file_name):
        #If exists, notify the user
        print(f"{csv_file_name} is already present in the directory")
    else:
        #If doesn't exist, download from kaggle
        download_movie_file(file_to_download = movie_file_kaggle)

    #split the main csv to small json files
    split_csv_to_json(csv_file = csv_file_name, saving_dir = saving_dir)

def download_movie_file(file_to_download):

    # Download latest version
    kaggle.api.dataset_download_files(file_to_download, path = '.', unzip = True)
    print("Movie dataset downloaded")

def split_csv_to_json(csv_file, saving_dir):
    
    #if the specified directory for storing json files doesn't exist, create it.
    if not os.path.exists(saving_dir):
        os.mkdir(saving_dir)

    while True:
        #option for user to select whether to rewrite existing files or not.
        rewrite_or_skip = input("If files already exist, what to do?\n1. Skip the file and don't rewrite.\n2. Rewrite with new file.\nChoose Option: ")
        if rewrite_or_skip == "1":
            skip = True
            break
        elif rewrite_or_skip == "2":
            skip = False
            break
        else:
            print("Invalid input. Try again.")
            continue


    #loop through the csv files in chunks of 1000 rows using pandas and converting into pandas dataframes 
    for i, data_chunk in enumerate(pd.read_csv(csv_file, chunksize = 1000)):

        #name for the json file. It also contains the path too in the beginning.
        new_file_name = f"{saving_dir}/Movies_{i+1}.json"

        #if a file with the name exist and user had selected to skip (don't rewrite) the file, the file is skipped.
        if os.path.isfile(new_file_name) and skip:
            continue

        #converting release date column to the required date format
        data_chunk['release_date'] = pd.to_datetime(data_chunk['release_date'], format = 'mixed').dt.strftime('%Y-%m-%d')
        
        #splitting 'genres', 'production_companies', 'production_countries' and 'spoken_languages' columns into array datatype
        #as these columns may contain multiple genres and doesn't have a fixed length
        data_chunk['genres'] = data_chunk['genres'].str.split(', ')
        data_chunk['production_companies'] = data_chunk['production_companies'].str.split(', ')
        data_chunk['production_countries'] = data_chunk['production_countries'].str.split(', ')
        data_chunk['spoken_languages'] = data_chunk['spoken_languages'].str.split(', ')

        #dropping the overview column
        data_chunk.drop('overview', axis = 1, inplace = True)

        #convert the dataframe to Newline-Delimited JSON file using orient and lines arguments
        data_chunk.to_json(new_file_name, index = False, orient = 'records', lines = True)

#call the main function
if __name__ == "__main__":
    main()
