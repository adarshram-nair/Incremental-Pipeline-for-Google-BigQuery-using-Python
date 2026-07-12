#importing required packages and modules
from google.cloud import storage, bigquery
from google.cloud.exceptions import NotFound
import datetime as dt
import pandas as pd


def main():
    
    #defining the location of the json file for authentication to Google Cloud
    #Note: Here the same login auth is used for both Google Cloud Storage and BigQuery as the service account has admin rights for both.
    SERVICE_ACCOUNT_JSON = "/path/for/gcp_authentication/json/file.json"
    
    #defining Google Cloud Storage (GCS) client
    storage_client = storage.Client.from_service_account_json(SERVICE_ACCOUNT_JSON)

    #defining Google Cloud BigQuery client
    bigquery_client = bigquery.Client.from_service_account_json(SERVICE_ACCOUNT_JSON)

    #defining the main bucket in GCS
    #Note: the bucket should be already present in GCS or the program exits
    main_bucket = "gcs_bucket_name"

    #defining dataset name. If the dataset is not present in BigQuery, it will be created
    bq_movies_dataset_name = "bigquery_project_name.dataset_name"

    #defining dataset location
    dataset_location = "bigquery_dataset_location"

    #defining the table name for the main table in BigQuery dataset for storing data from the json files from GCS.
    #Here it is defined as 'movies_details'.
    #In comments this table may be referred as 'main table'
    movies_table_name = f"{bq_movies_dataset_name}.movies_details"

    #defining the table name for storing details of time when data of each json file was uploaded to BigQuery. Basically like a metadata table.
    #Here it is defined as 'json_upd_det'
    #In comments this table may be referred as 'metadata table'
    json_updt_detail_table_name = f"{bq_movies_dataset_name}.json_upd_det"

    #defining the schema of the main movies table
    movies_table_schema = [
        #the below columns except the last column (data_ingested_at), is same as that of the json files present in GCS
            bigquery.SchemaField("movie_id", "INTEGER", mode="NULLABLE"),
            bigquery.SchemaField("title", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("vote_average", "NUMERIC", mode="NULLABLE", precision = 2),
            bigquery.SchemaField("vote_count", "INTEGER", mode="NULLABLE"),
            bigquery.SchemaField("status", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("release_date", "DATE", mode="NULLABLE"),
            bigquery.SchemaField("revenue", "INTEGER", mode="NULLABLE"),
            bigquery.SchemaField("adult", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("budget", "INTEGER", mode="NULLABLE"),
            bigquery.SchemaField("imdb_id", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("original_language", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("original_title", "STRING", mode="NULLABLE"),
            bigquery.SchemaField("popularity", "NUMERIC", mode="NULLABLE", precision = 5),
            bigquery.SchemaField("genres", "STRING", mode="REPEATED"),
            bigquery.SchemaField("production_companies", "STRING", mode="REPEATED"),
            bigquery.SchemaField("production_countries", "STRING", mode="REPEATED"),
            bigquery.SchemaField("spoken_languages", "STRING", mode="REPEATED"),
            #the column 'data_ingested_at' will record the time when the data was uploaded in BigQuery.
            #This column will help in filtering out repeated rows while adding data to materialized view.
            bigquery.SchemaField("data_ingested_at", "TIMESTAMP", default_value_expression='CURRENT_TIMESTAMP()')
            ]

    #defining the schema of the metadata table
    json_upld_detail_table_schema = [
            #Column: 'json_file_name' records the name of the json files present in GCS
            bigquery.SchemaField("json_file_name", "STRING", mode="REQUIRED"),
            #Column: 'json_updated_at' records the time at which the file was uploaded/updated in GCS
            bigquery.SchemaField("json_updated_at", "TIMESTAMP", mode="REQUIRED"),
            #Column: 'record_updated_at' records the time at which the above 2 columns ('json_file_name','json_updated_at') were updated for the row.
            bigquery.SchemaField("record_updated_at", "TIMESTAMP", mode="REQUIRED"),
            #Column: 'uploaded_to_movies_details_at' records the time at which the data of the json file is updated to the BigQuery main table
            bigquery.SchemaField("uploaded_to_movies_details_at", "TIMESTAMP", mode="NULLABLE")
            ]
    
    #defining the name of the materialized view.
    #Here it is defined as 'mv_movies'
    #The materialized view (MV) will be created to select only the recent row for a particular 'movie_id'.
    #And the MV also ignores rows with null values in 'title' and 'movie_id' columns
    mv_movies_name = f"{bq_movies_dataset_name}.mv_movies"
    
    #calling the function 'list_buckets' to get list of buckets in GCS
    bucket_list = list_buckets(strg_client = storage_client)
    #if the bucket doesn't exist in GCS, the program is exited
    if main_bucket not in bucket_list:
        print("The required Bucket not found. Please check.")
        return None

    #calling the function 'check_create_dataset' to check whther the dataset exists or not. If not, create.
    check_create_dataset(bq_client=bigquery_client, dataset_name = bq_movies_dataset_name, dataset_location = dataset_location)

    #calling the function 'check_create_tables' to check whether required tables exists or not. If any of them doesn't exist, create.
    check_create_tables(bq_client = bigquery_client,
                        movies_table_name = movies_table_name, movies_table_schema = movies_table_schema,
                        json_updt_detail_table_name = json_updt_detail_table_name, json_upld_detail_table_schema = json_upld_detail_table_schema)
    
    #calling the function 'check_create_mv' to check whether the materilaized view for filtered data (only recent data) exists or not. If not, create.
    check_create_mv(bq_client = bigquery_client, dataset_location=dataset_location, mv_name = mv_movies_name, movies_table_name = movies_table_name)

    #calling the function 'insert_to_movies_json_dtl_table' to insert new data into json_dtl_table.
    #The function returns True if any record is inserted into the table.
    if (insert_to_movies_json_dtl_table(strg_client = storage_client, bucket_name = main_bucket,
                                 bq_client = bigquery_client, dataset_location=dataset_location,
                                 json_updt_detail_table_name = json_updt_detail_table_name,
                                 #the column 'uploaded_to_movies_details_at' is ignored as it will be updated separately after uploading to the main table.
                                 json_upld_detail_data_insert_schema = json_upld_detail_table_schema[0:-1])
    ):#if the funcation returns True, then the functions insert_json_to_movies_table and insert_json_to_movies_table are called
        
        #calling the function to insert data into movies table and update the json_upd_det table's uploaded_to_movies_details_at column
        insert_json_to_movies_table(bucket_name = main_bucket,
                                bq_client = bigquery_client, dataset_location = dataset_location,
                                json_updt_detail_table_name = json_updt_detail_table_name,
                                #the column 'data_ingested_at' is ignored for the table schema while inserting as it will be automatically inserted.
                                movies_table_data_insert_schema = movies_table_schema[0:-1],
                                movies_table_name = movies_table_name)
        #calling the function 'refresh_mv'to refresh materialized view
        refresh_mv(bq_client = bigquery_client, dataset_location = dataset_location, mv_name = mv_movies_name)

#function to list all buckets in GCS and returns the list
def list_buckets(strg_client):

    buckets_iterator = strg_client.list_buckets(return_partial_success=True)

    bucket_list = []
    for page in buckets_iterator.pages:

        for bucket in page:
            bucket_list.append(bucket.name)

    return bucket_list

#function to check whther the dataset exists or not. If not, it creates it.
def check_create_dataset(bq_client, dataset_name, dataset_location ):

    try:
        bq_client.get_dataset(dataset_name)
        print("Dataset {} already exists".format(dataset_name))
    except NotFound:
        #create dataset
        dataset = bigquery.Dataset(dataset_name)
        dataset.location = dataset_location
        dataset = bq_client.create_dataset(dataset, timeout=30)  # Make an API request.
        print("Created dataset {}.{}".format(bq_client.project, dataset.dataset_id))
    
    return None

#function to check whether the required tables exists or not, If any of them doesn't exist, it will create it.
def check_create_tables(bq_client,
                        movies_table_name, movies_table_schema,
                        json_updt_detail_table_name, json_upld_detail_table_schema
                        ):
    
    try: #check whether the movies table exists
        bq_client.get_table(movies_table_name)
        print(f"{movies_table_name} is already present")
    
    except NotFound: #create the movies table
        movies_table = bigquery.Table(movies_table_name, schema=movies_table_schema)
        movies_table.time_partitioning = bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.YEAR,
            field="release_date"
            )
        movies_table = bq_client.create_table(movies_table)  # Make an API request.
        print(f"Created table {movies_table_name}")
        
    try: #check whther the json upload details table exists or not
        bq_client.get_table(json_updt_detail_table_name)
        print(f"{json_updt_detail_table_name} is already present")
    except NotFound: #create the json upload details table
        json_process_detail_table = bigquery.Table(json_updt_detail_table_name, schema=json_upld_detail_table_schema)
        json_process_detail_table = bq_client.create_table(json_process_detail_table)
        print(f"Created table {json_process_detail_table}")

    return None

#function to check whether the required materialized view exists or not. If not, it creates it.
def check_create_mv(bq_client, dataset_location, mv_name, movies_table_name):
        
    try: #check whether the mv exists
        bq_client.get_table(mv_name)
        #print(f"{mv_name} is already present")
        return None
    
    except NotFound: #create the mv
        #the MV is created with all the columns of the main table except the column 'data_ingested_at'.
        #the MV ignores rows with null values in columns 'title' and 'movie_id'.
        #if there are multiple records for the same 'movie_id' then the most recent record is selected.
        #This is done by sorting it in descending pattern for the following columns in the same order:
        #1. data_ingested_at, 2. vote_count, 3. revenue

        mv_create_statement = f"""
        CREATE MATERIALIZED VIEW {mv_name}
        PARTITION BY DATE_TRUNC(release_date, YEAR)
        OPTIONS(
          ALLOW_NON_INCREMENTAL_DEFINITION = TRUE,
          ENABLE_REFRESH = FALSE,
          MAX_STALENESS = INTERVAL 1 DAY
        )
        AS
        SELECT * EXCEPT (data_ingested_at, ranking)
        FROM
        (
        SELECT t.*, ROW_NUMBER() OVER(PARTITION BY movie_id ORDER BY data_ingested_at DESC, vote_count DESC, revenue DESC) as ranking
        FROM {movies_table_name} as t
        WHERE t.movie_id IS NOT NULL AND t.title IS NOT NULL
        )
        WHERE ranking = 1
        ;
        """

        mv_creation = bq_client.query(mv_create_statement, location = dataset_location)
        mv_creation.result()#waits for the creation of the MV
        print('Materialized View Created')

    return None

#function to insert data into the metadata table
def insert_to_movies_json_dtl_table(strg_client, bucket_name,
                                 bq_client, dataset_location,
                                 json_updt_detail_table_name, json_upld_detail_data_insert_schema):

    #get list of files from GCS and insert the data into a pandas dataframe (files_cs_df) -start
    record_updated_time = dt.datetime.now(dt.timezone.utc)
    blobs = strg_client.list_blobs(bucket_name)
    
    files_details = dict()

    for i, blob in enumerate(blobs):
        #ignore the files which are not in json file format
        if blob.name[-5:] == ".json":
            files_details[i]= [blob.name, blob.updated]
        else:
            continue
    
    #if there are no json files in GCS, the program returns False
    if len(files_details) == 0:
        return False

    #create pandas datafram to store the records received from GCS
    files_cs_df = pd.DataFrame.from_dict(files_details, orient = 'index', columns = ["json_file_name", "json_updated_at"])

    #get list of files from Cloud storage and insert the data into a dataframe (files_cs_df) -end

    #get data present in json_upld_detail_table from bigquery -start
    sql_query = f"select json_file_name, json_updated_at from {json_updt_detail_table_name}"
    files_bq_df = bq_client.query(sql_query, location = dataset_location).result().to_dataframe()
    #get data present in json_upld_detail_table from bigquery -end

    #get new/updated data that is not present in bigquery -start
    new_files_df = pd.merge(left = files_cs_df, right = files_bq_df, how = "left", on = "json_file_name", suffixes = ("_cs", "_bq"))
    new_files_df = new_files_df.loc[(new_files_df.json_updated_at_cs != new_files_df.json_updated_at_bq) | new_files_df.json_updated_at_bq.isnull()]
    new_files_df = new_files_df.drop("json_updated_at_bq", axis = 1)
    new_files_df = new_files_df.rename(columns={"json_updated_at_cs" : "json_updated_at"})
    new_files_df["record_updated_at"] = record_updated_time
    #get new/updated data that is not present in bigquery -end

    if len(new_files_df.index) == 0:
        #if there are no new/updated files in GCS, the function returns False
        return False

    #load data into bigquery json_upld_detail_table -start
    json_upld_detail_insert_job_config = bigquery.LoadJobConfig(
        schema = json_upld_detail_data_insert_schema
    )

    json_upld_detail_insert_job = bq_client.load_table_from_dataframe(
    dataframe=new_files_df, destination=json_updt_detail_table_name, job_config=json_upld_detail_insert_job_config
    )
    json_upld_detail_insert_job.result() # Wait for the job to complete.
    #load data into bigquery json_upld_detail_table -end

    #if any data is inserted in the metadata table, it will return True      
    return True

#function to insert data into main table
def insert_json_to_movies_table(bucket_name,
                               bq_client, dataset_location,
                               json_updt_detail_table_name, movies_table_data_insert_schema,
                               movies_table_name):
   
    #sql query to get data from bigquery json_upd_det -start
    sql_query = f"select json_file_name from {json_updt_detail_table_name} where (uploaded_to_movies_details_at is NULL)"
    json_upld_bq_df = bq_client.query(sql_query, location = dataset_location).result().to_dataframe()
    files_list = list(json_upld_bq_df.json_file_name)
    if len(files_list) == 0:
        return None
    #sql query to get data from bigquery json_upd_det -end

    #insert data into movies table and update the json_upd_det table's uploaded_to_movies_details_at column -start
    for file_name in files_list:
        movies_insert_job_config = bigquery.LoadJobConfig(
            schema = movies_table_data_insert_schema,
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON
        )
        uri = f"gs://{bucket_name}/{file_name}"
        try:
            load_job = bq_client.load_table_from_uri(
                uri,
                movies_table_name,
                location=dataset_location,
                job_config=movies_insert_job_config,
            )
            load_job.result()  # Waits for the job to complete.
            stag_file_updt_time = dt.datetime.now(dt.timezone.utc)

            #sql dml statement to update json_upd_det table's uploaded_to_movies_details_at column
            dml_stmnt = f"""
            update `{json_updt_detail_table_name}`
            set uploaded_to_movies_details_at = timestamp('{stag_file_updt_time}')
            where uploaded_to_movies_details_at is null and json_file_name = '{file_name}'
            """
            update = bq_client.query(dml_stmnt, location = dataset_location)
            update.result() #waits for the update to complete
            print(f"Updated {json_updt_detail_table_name}.uploaded_to_movies_details_at")
        except Exception as e:
            print(f"Can't upload {file_name} due to Exception: {e}")
    #insert data into movies table and update the json_upd_det table's uploaded_to_movies_details_at column -end

    return None

def refresh_mv(bq_client, dataset_location,  mv_name):
    # Refresh MV -start
    mv_refresh_statement = f"CALL BQ.REFRESH_MATERIALIZED_VIEW('{mv_name}')"
    mv_refresh = bq_client.query(mv_refresh_statement, location = dataset_location)
    mv_refresh.result() #waits for the mv refresh to complete
    print('Materialized View Refreshed')
    # Refresh MV -end

    return None

#call the main function
if __name__ == "__main__":
    main()