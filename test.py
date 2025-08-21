from fastapi import FastAPI, UploadFile, Depends, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import  logging, io, os, json, re, requests, ssl, certifi

from hubspot import HubSpot
from hubspot.crm.properties import PropertyCreate
from hubspot.crm.contacts import (
    PublicObjectSearchRequest, Filter, FilterGroup,
    SimplePublicObjectInputForCreate, SimplePublicObjectInput
)
from motor.motor_asyncio import AsyncIOMotorDatabase
from database import connect_db, close_db, get_db

# Configure SSL context
ssl_context = ssl.create_default_context(cafile=certifi.where())
os.environ['SSL_CERT_FILE'] = certifi.where()





from fastapi import HTTPException
from hubspot.crm.lists import ListSearchRequest, ApiException





from hubspot.crm.lists import ListSearchRequest, ApiException


import os
import hubspot
from hubspot.crm.lists import ListSearchRequest
from hubspot.crm.companies import BatchReadInputSimplePublicObjectId
from hubspot.crm.lists.exceptions import ApiException
from pprint import pprint

hubspot_client = HubSpot(
    access_token="pat-na1-e0bd70dc-94c5-44ac-9d75-ef4e844bff75",
    api_client_configuration={"ssl_context": ssl_context}
    
)








import requests

def get_all_record_ids(hubspot_client, list_id):
    record_ids = []
    after = None

    while True:
        url = f"https://api.hubapi.com/crm/v3/lists/{list_id}/memberships"
        params = {"after": after} if after else {}

        response = requests.get(url, headers={
            "Authorization": f"Bearer {hubspot_client.access_token}",
            "Content-Type": "application/json"
        }, params=params)

        if response.status_code != 200:
            raise Exception(f"HubSpot API error: {response.status_code}, {response.text}")

        data = response.json() 
        
        

        # collect recordIds
        record_ids.extend([item["recordId"] for item in data.get("results", [])])

        # check if there's another page
        paging = data.get("paging", {})
        next_page = paging.get("next", {})
        after = next_page.get("after")

        if not after:
            break

    return record_ids









def fetch_companies(hubspot_client, record_ids):
    def chunks(lst, size=100):
        """Yield successive chunks of size (default 100)."""
        for i in range(0, len(lst), size):
            yield lst[i:i + size]

    companies = []

    for chunk in chunks(record_ids, 100):
        batch_response = hubspot_client.api_request({
            "method": "POST",
            "path": "/crm/v3/objects/companies/batch/read",
            "body": {
                "properties": ["name", "domain", "industry", "phone", "city", "country"],
                "inputs": [{"id": oid} for oid in chunk]
            }
        }).json()

        results = batch_response.get("results", [])
        companies.extend(results)

    print(f" {len(companies)} companies fetched successfully")
    return companies













def get_companies_from_list(list_name: str):
    # 1. Search for list by name
    search_body = {
        "query": list_name,
        "limit": 1,
         # must use a valid enum
    }

    response = hubspot_client.api_request({
        "method": "POST",
        "path": "/crm/v3/lists/search",
        "body": search_body
    })

    data = response.json()
    

    lists = data.get("lists", [])

    target_list = next((lst for lst in lists if lst.get("name") == list_name), None)

    if not target_list:
        print(f" List '{list_name}' not found")
    else:
        print(f" Found list: {target_list['name']} (ID: {target_list['listId']})")


    memberships = hubspot_client.api_request({
        "method": "GET",
        "path": f"/crm/v3/lists/{target_list['listId']}/memberships"
    }).json()

    print(memberships)
   
    target_list_id = target_list['listId']  
    record_ids = get_all_record_ids(hubspot_client, list_id=target_list_id)
    print(len(record_ids), "records found")
    print(record_ids)

    companies = fetch_companies(hubspot_client, record_ids)


    if not record_ids:
        print("No objects in this list.")
        return []

    batch_response = hubspot_client.api_request({
    "method": "POST",
    "path": "/crm/v3/objects/companies/batch/read",
    "body": {
        "properties": ["name", "domain", "industry", "phone", "city", "country"],
        "inputs": [{"id": oid} for oid in record_ids]  # <-- FIXED
    }
    }).json()


    companies = []
    for company in batch_response.get("results", []):
        props = company.get("properties", {})
        companies.append({
            "id": company.get("id"),
            "name": props.get("name"),
            "domain": props.get("domain"),
            "industry": props.get("industry"),
            "phone": props.get("phone"),
            "city": props.get("city"),
            "country": props.get("country"),
        })

    print(f" Coapny '{companies}' ye")
    return companies


# Example usage
get_companies_from_list("test")


