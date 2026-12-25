# Definitions and formulas

## Unit fill rate

Units supplied immediately from stock, divided by total units demanded in
the reporting period.

```text
unit fill rate = units supplied immediately / units demanded
```

Units supplied later from a backorder do not count in the numerator. Whether
cancelled demand, promotional demand, or demand from a closed location stays
in the denominator is a reporting decision. Make the decision once, write it
down, and use the same denominator for the target and the result.

## Cycle service level

Replenishment cycles completed without a stockout, divided by total
replenishment cycles in the reporting period.

```text
cycle service level = cycles without a stockout / replenishment cycles
```

Cycle service level says nothing about how many units were short when a
stockout happened. A cycle with one unit short and a cycle with one thousand
units short both count as one cycle with a stockout. That is why cycle
service level and unit fill rate can move in different directions, and why
reporting one while targeting the other misleads the reader.

## Line fill rate and order fill rate

```text
line fill rate  = order lines filled complete / order lines
order fill rate = orders filled complete / orders
```

Order fill rate is normally the lowest of the three fill rates, because one
short line makes the whole order incomplete.

## Safety stock

For a target cycle service level, with normally distributed demand during
lead time:

```text
safety stock = z * standard deviation of demand during lead time
```

With demand variability only:

```text
standard deviation of demand during lead time
    = demand standard deviation per day * sqrt(lead time in days)
```

With demand variability and lead time variability:

```text
standard deviation of demand during lead time
    = sqrt(lead time in days * demand standard deviation per day^2
           + mean daily demand^2 * lead time standard deviation in days^2)
```

The reorder point is mean demand during lead time plus safety stock:

```text
reorder point = mean daily demand * lead time in days + safety stock
```

## Limits

- The normal assumption fits steady demand better than slow moving or
  intermittent demand. For slow movers, a discrete distribution such as
  Poisson or negative binomial usually describes demand during lead time
  better.
- The z value converts a cycle service level target into safety stock. It
  does not convert a unit fill rate target. Sizing safety stock from a fill
  rate target needs the expected shortage calculation, which this package
  does not yet provide.
- Counts from different scopes do not belong in one rate. If the numerator
  covers one warehouse and the denominator covers three, the audit can flag
  a rate above 100 per cent, but it cannot repair the scope.
- A rate based on very few cycles is unstable. Report the cycle count beside
  the percentage so the reader can judge how much weight it carries.
