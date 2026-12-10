# Prompt Log

## 2026-12-10 20:32:55 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> This session is for an interview assessment, make sure to save the entire prompt log and include their timestamps in a markdown file.

## 2026-12-10 20:34:44 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> [Image #1] This is the assignment lets first get familar with the API 
> 
> https://www.sec.gov/search-filings/edgar-application-programming-interfaces
> https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data

## 2026-12-10 20:38:54 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I added user agent to my .env file

## 2026-12-10 20:41:05 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> Before we actually go ahead, lets test the API with curl commands

## 2026-12-10 20:43:42 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> okay now lets write a dummy python function to which takes the ticker and downloads the report

## 2026-12-10 20:45:56 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> before we go ahead remove the subagent clutter from the promt log

## 2026-12-10 20:48:07 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> Now i see that you have hardcoded some urls, pelase add them to env file and also lets add a setting file with environment support.

## 2026-12-10 20:49:23 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> Lets use pydantic instead of dataclass

## 2026-12-10 20:56:47 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> Lets make sure that we have nice CLI interface which can support multiple tickers  
> make sure to use modern CLI lib such as click

## 2026-12-10 20:59:32 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> the module name should not start with verb 
> and also fetch_10k should not be an interface. we should have main file as entrypoint

## 2026-12-10 21:00:19 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> lets also restructure the project with src/  
> we might need to group modules based on functionality later

## 2026-12-10 21:00:48 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> that looks good for now

## 2026-12-10 21:02:01 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> but lets not have main there as it is the root cli interface, we can put it directly udner src/

## 2026-12-10 21:03:00 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> lets also setup logging before it is too late and log level should be supported in settings

## 2026-12-10 21:08:03 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I would move stting file out

## 2026-12-10 21:11:14 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> now we need to extend CLI interface where we can add PDF conversion, we just need --output pdf

## 2026-12-10 21:23:35 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> So as i understand all reports are written in the same format ?

## 2026-12-10 21:25:05 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I think to make this more usefull our CLI can support filtering to include items 
> 
> --include item1A ... 
> 
> 
> becasue it might be that the entire report contains info we do not want

## 2026-12-10 21:28:54 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I decided to skip this, i guess the better idea could be that giving schema to an AI agent to compile the report to the schema, then it is going to be very easy to generate different report PDFs, but this is just for a record

## 2026-12-10 21:29:58 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I think it is a good checkpoint to commit

## 2026-12-10 21:30:21 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> create .env.example file and commit it as well

## 2026-12-10 21:31:05 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> lets try  The Exxon failure again

## 2026-12-10 21:33:42 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> yes

## 2026-12-10 21:40:59 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> this looks like a classic data pipeline where we can use a DAG tool such as ariflow 
> 
> tickers -> [fetch htm report] -> [generate pdf report] 
> 
> this will help us to process tickers in parallel (without implementing any parallelism) with retries because there is rate limiting
> In production scenario we can store the reports in a document store sucha as S3 and then pick it up in the next step 
> 
> To demonstrate this we can spin up airflow in docker compose with volume mounts one for htm and other one for the pdf

## 2026-12-10 21:58:44 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> I have cleaned disc space docker should work now

## 2026-12-10 22:06:35 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> lets add one change before we do more test, i think in the htm and pdf volumes we can add timestamped folder for better structure

## 2026-12-10 22:15:37 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> push

## 2026-12-10 22:20:33 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> How would you restructure this repo based on python best practices

## 2026-12-10 22:22:01 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> okay sounds good

## 2026-12-10 22:27:00 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> yes directly to main

## 2026-12-10 22:39:52 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> Please highilgt the user agent part for the reader to not miss it, it is an important step

## 2026-12-10 22:41:50 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> How many times in a year does a company file this report

## 2026-12-10 22:49:54 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> add CI part to readme as well

## 2026-12-10 22:51:12 CET

Session: `47caf429-75c9-4dca-b675-d3fb7a949787`

> i fixed them rebase on it 
> 
> also i think defualt file format is htm not html

