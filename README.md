# Development of an Incremental Pipeline for Google BigQuery using Python
An Incremental Pipeline Project using Google BigQuery to read data regarding Movies from files uploaded in Google Cloud Storage using Python script.

## Table of Contents
1. Aim of the Project
2. Tools Used
3. Data Used for Processing
4. Process Followed in the Project
5. Future Scope of Development
6. Usage of Uploaded Files
7. License
8. Contact Information

## Aim of the Project
To develop an incremental pipeline for Google BigQuery using Python to read and analyze data from files that are uploaded in Google Cloud Storage.
The Development includes:
1. Creation of Dataset, Tables and Materialized View
2. Reading data from Google Cloud Storage
3. Uploading and updating data in the Tables and Materialized Views
The development will only use Python scripts to perform all the said operations without the help of GUI and Google Cloud console.

## Tools Used
1. Google BigQuery
2. Google Cloud Storage (GCS)
3. Python
4. Pandas

## Data Used for Processing
The source dataset is downloaded from Kaggle.  
Dataset: Movies  
File type: Single .csv file (Movies.csv)  
Uploaded by: Mohammed Alsubaie  
Link: [https://www.kaggle.com/datasets/mohammedalsubaie/movies](https://www.kaggle.com/datasets/mohammedalsubaie/movies)  
Uploaded under license: [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0)  

The dataset has more than 1 million rows representing details of Movies.  
This dataset is further processed in the subsequent steps of the project. The processing of files is required for accurate data loading and to mimic real life scenarios of data loading.  

Overview of how the data has been modified in the project:
1. While setting up files for GCS:  
a. Dropped the 'overview' column  
b. Converted the columns 'genres', 'production_companies', 'production_countries' and 'spoken_languages' into arrays.  
c. Split the data into chunks of 1000 rows and saved it into json files with new names for each file.
2. While uploading to Tables and Materialized View (MV) in BigQuery:  
a. Uploading to Table: Added a column data_ingested_at into the BigQuery table.  
b. Uploading to MV: Dropped rows with null values in columns 'movie_id' and 'title'.  
c. Uploading to MV: Dropped repeating 'movie_id' rows as per filtering logic mentioned in '3_bigquery_setup_n_upload.py' file.

The processed data will not be shared in this repository.

## Architectural Flow
Data Preparation for GCS --> Upload data to GCS --> Setting up BigQuery Dataset, Tables and Materialized View --> Inserting and Updating data to BigQuery Tables --> Refreshing the Materialized View

## Process Followed in the Project
1. Data Preparation for GCS (1_download_setup_n_files_kaggle.py):  
a. Downloaded the source dataset from Kaggle (.csv file).  
b. Split it into chunks of 1000 rows using pandas.  
c. Drop the non required column/s.  
d. Convert the rows with repeated and non fixed number of values to arrays so that the columns can be defined with 'REPEATED' mode in BigQuery.  
e. Save the files into Newline-Delimited JSON (NDJSON) files. This is required as files has to be saved in a file type which will make BigQuery understand to read data for 'REPEATED' mode columns and NDJSON file supports this operation.
2. Upload data to GCS (2_manual_upload_to_gcs.py):  
a. Manually select the path and file to upload to GCS bucket.
3. Setting up BigQuery Dataset, Tables and Materialized View (3_bigquery_setup_n_upload.py):  
a. Create (if not present) dataset in BigQuery. This dataset will have the required Tables and Materialized View.  
b. Create (if not present) the following 2 tables: 'movies_details' and 'json_upd_det'. The 'movies_details' table will be partitioned by YEAR of 'release_date' column and will have the data uploaded from GCS and the 'json_upd_det' table will have the data of the JSON files present in GCS and the time at which their data will get uploaded to BigQuery.  
c. Create Materialized View 'mv_movies'. The Materialized View will have cleaned data that has only one row per 'movie_id' column and rows without null values in 'movie_id' and 'title' columns. The Materialized View will be partitioned by YEAR of 'release_date' column.  
4. Inserting and Updating data to BigQuery Tables (3_bigquery_setup_n_upload.py):  
a. Check JSON files in the GCS bucket. And if any file is updated/uploaded, insert the file name and updated time into the 'json_upd_det' table.  
b. Insert the data from the updated/uploaded JSON files to the 'movies_details' table along with the timestamp of the insertion.  
c. Update the 'json_upd_det' table with the BigQuery data upload timestamp for every particular JSON file.
5. Refreshing the Materialized View:  
a. Refresh the Materialized View 'mv_movies' to get the updated data.

## Future Scope of Development
1. Use file format which is more read efficient like parquet and avro file formats.
2. Views can be created as per the analysis requirement.
3. Data Visualization tools such as Google Data Studio.
4. If the data source is completely sure of the data being not repetitive and provides clean data, then the usage of materialized view can be removed and the data can be directly queried from the 'movies_details' table itself.
5. Schedule the 3rd script (3_bigquery_setup_n_upload.py) to run as soon as a file gets uploaded in GCS bucket. This can be done using scheduler tools like Google Cloud Run.

## Usage of Uploaded Files
### Prerequisites
1. Python should be installed.
2. Kaggle API setup for downloading data from Kaggle.
3. Google Cloud Billing Account.
4. Google Cloud Service Accounts with required rights (the service account used here has BigQuery Admin and Storage Admin rights).
5. Authentication key for Service Accounts.

### To replicate the process followed in the project
1. Clone the repository.
2. Run 'pip install -r requirements.txt' to install the required packages (ignore if already done).
3. Add the Service Account authenticator JSON files to the directory.
4. Make changes to the parameters in the 'main' function of the 3 files as per required.
5. Run the python files.

## License
The project is licensed under the MIT license - see the [LICENSE](https://github.com/adarshram-nair/Incremental-Pipeline-for-Google-BigQuery-using-Python/blob/main/LICENSE) file for details.

## Contact Information
Adarshram Nair  
Email - nair.adarshram@gmail.com  
LinkedIn Profile- [linkedin.com/in/adarshram-nair](https://www.linkedin.com/in/adarshram-nair/)
