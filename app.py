import requests
import csv
import re
import argparse

# Heuristic function to check if affiliation is non-academic
def is_non_academic(affiliation):
    academic_keywords = ["university", "college", "hospital", "institute", "center", "school", "dept", "laboratory"]
    return all(word not in affiliation.lower() for word in academic_keywords)

# Step 1: Get PubMed IDs for the search query
def fetch_pubmed_ids(query):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {"db": "pubmed", "term": query, "retmode": "json", "retmax": 20}
    response = requests.get(url, params=params)
    return response.json()["esearchresult"]["idlist"]

# Step 2: Get paper details
def fetch_summary(pmid):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    params = {"db": "pubmed", "id": pmid, "retmode": "json"}
    response = requests.get(url, params=params)
    return response.json()["result"][pmid]

# Step 3: Extract email (if available)
def fetch_email(pmid):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    params = {"db": "pubmed", "id": pmid, "retmode": "text", "rettype": "abstract"}
    response = requests.get(url, params=params)
    text = response.text
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return emails[0] if emails else ""

# Step 4: Process paper to find non-academic authors
def process_paper(pmid, debug=False):
    summary = fetch_summary(pmid)
    authors = summary.get("authors", [])
    non_academic_authors = []
    company_affiliations = set()

    for author in authors:
        name = author.get("name", "")
        affiliation = author.get("affiliation", "")
        if affiliation and is_non_academic(affiliation):
            non_academic_authors.append(name)
            company_affiliations.add(affiliation)

    if company_affiliations:
        return {
            "PubmedID": pmid,
            "Title": summary.get("title", ""),
            "Publication Date": summary.get("pubdate", ""),
            "Non-academic Author(s)": "; ".join(non_academic_authors),
            "Company Affiliation(s)": "; ".join(company_affiliations),
            "Corresponding Author Email": fetch_email(pmid)
        }

# Step 5: CLI and file saving
def main():
    parser = argparse.ArgumentParser(description="Fetch PubMed papers with non-academic authors")
    parser.add_argument("query", help="PubMed search query")
    parser.add_argument("-f", "--file", help="CSV output filename")
    parser.add_argument("-d", "--debug", action="store_true", help="Enable debug logs")
    args = parser.parse_args()

    pmids = fetch_pubmed_ids(args.query)
    results = []

    for pmid in pmids:
        if args.debug:
            print(f"Checking paper {pmid}")
        try:
            info = process_paper(pmid, debug=args.debug)
            if info:
                results.append(info)
        except Exception as e:
            if args.debug:
                print(f"Error with {pmid}: {e}")

    if results:
        if args.file:
            with open(args.file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=results[0].keys())
                writer.writeheader()
                writer.writerows(results)
            print(f"✅ Results saved to {args.file}")
        else:
            for row in results:
                print(row)
    else:
        print("No papers found with non-academic authors.")

if __name__ == "__main__":
    main()
