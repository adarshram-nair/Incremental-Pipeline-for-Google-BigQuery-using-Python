#importing required packages and modules
from google.cloud import storage
import os

def main():

    #defining the location of the json file for authentication to Google Cloud
    SERVICE_ACCOUNT_JSON = "/path/for/gcp_authentication/json/file.json"

    #defining Google Cloud Storage client
    storage_client = storage.Client.from_service_account_json(SERVICE_ACCOUNT_JSON)

    #name of the bucket in which the json data files will be uploaded.
    #Note: This mentioned bucket should be already present in Google Cloud Storage (GCS) 
    main_bucket = "gcs_bucket_name"

    #default directory of file in local machine (user has the option to change the directory)
    default_file_directory = "/default/directory/in/local/machine"
    
    #calling function to upload the file to GCS 
    upload_file_to_gcs(strg_client=storage_client, bckt_name=main_bucket, def_src_file_dir=default_file_directory)

#function to upload the file to GCS 
def upload_file_to_gcs(strg_client, bckt_name, def_src_file_dir=None):

    #loop to get correct input from user for file path
    while True:
        #input for user to enter the source path or select the default path
        source_directory_by_user = input(f"Enter the source folder path (press enter for deault path '{def_src_file_dir}'): ")
        if source_directory_by_user == '':
            src_file_dir = def_src_file_dir
        else:
            src_file_dir = source_directory_by_user

        #check whether the selected path exists or not, if not, the loop continues
        if not os.path.exists(src_file_dir):
            print(f"Invalid Directory: '{src_file_dir}'. Input correct path.")
            continue
        else:
            break

    #input for user to enter the source path or select the file from the mentioned path
    while True:
        #input for user to mention the file.
        source_file_by_user = input('Enter the file name from directory to upload: ')
        #create the full path using path and file name 
        source_file = f"{src_file_dir}/{source_file_by_user}"

        #check whether the file exists or not       
        if not os.path.isfile(source_file):
            #if not exists, ask the user again for file name
            print(f"Invalid file path ('{source_file}'). Input correct path.")
            continue
        else:
            #if exists, create the blob file for the mentioned file
            bucket = strg_client.bucket(bckt_name)
            blob = bucket.blob(source_file_by_user)
            break

    #call function to check whether the file already exists in the GCS bucket or not
    if file_already_exists(strg_client = strg_client, bckt_name = bckt_name, source_file_name = source_file_by_user):

        #user can choose whther to upload the file or not if file of same name exists in GCS    
        upload_or_not = input(f"The file '{source_file_by_user}' already exists in GCS bucket '{bckt_name}'.\nEnter 'Y' to upload it or press any other input to cancel the upload: ")
        
        #if the user selects to cancel the operation due to existance of file with same name then this function is exited.
        if upload_or_not not in ('Y', 'y'):
            print("Upload Cancelled by user.")
            return None

    #if the file doesn't exist in GCS or the user had selected to upload it, then it will be uploaded to GCS bucket
    blob.upload_from_filename(source_file)

    print(
        f"File {source_file} uploaded to bucket GCS bucket: {bckt_name}."
    )

    return None

    
#function to check whether a given file exists or not in GCS
def file_already_exists(strg_client, bckt_name, source_file_name):

    blobs = strg_client.list_blobs(bckt_name)

    for blob in blobs:
            if blob.name == source_file_name:
                 return True
            else:
                continue
            
    return False

#call the main function
if __name__ == "__main__":
    main()