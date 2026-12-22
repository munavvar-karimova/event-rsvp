# Service level objectives

Both objectives are measured over 30 days from the request log, where every line has `status` and
`duration\_ms`. Only `/v1` requests count. Health checks are left out because they are frequent and
cheap and would make the numbers look better than they are.

## 1\. Availability: 99.5% of requests are answered without a 5xx error

This allows about 3.6 hours of full downtime per month. People respond to an event days before it
starts, so a short outage is annoying but they can try again later. The service runs as one
container with a SQLite file, so every update or host restart means a short interruption. A target
like 99.9% (43 minutes per month) would need a second instance and a different database, which is
not justified here. 4xx answers are not counted as failures, because there the service did its job.

A request that gets no answer because the service is down does not appear in its own log. For that
part an external check of `/health` once a minute is needed.

## 2\. Response time: 95% of requests finish within 200 ms

Up to about 200 ms a page that uses the API still feels immediate. The percentile is used instead of
the average because an average hides slow requests.

## Resilience measures

* **Rate limiting.** One client cannot use up the capacity of the others. Over the limit the answer
is 429 with a `Retry-After` header.
* **Lock timeout.** A write waits up to 5 seconds for the database lock instead of failing at once.
* **Safe retries.** Joining an event is a `PUT`, so a client that lost the answer can send the same
request again without taking a second place.

