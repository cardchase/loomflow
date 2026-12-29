# Getting started

This guide takes about ten minutes. It assumes that Loomflow is [installed](installation.md) and open in your browser.

## Run an example

1. On the empty canvas, choose **Sales report**. You can also find the examples under **File > Open…**.
2. Select **Run**, or press `Ctrl Enter`.
3. Select the **Match customers** tool. Its settings are on the right. Its rows are below the canvas.

The small green text under a tool shows how many rows came out. A Join has three outputs: `J` for rows that matched, and `L` and `R` for rows from the left and right input that did not. In this example, 14 orders have no known customer, and they come out of `L`.

| Example | What it shows |
| --- | --- |
| Sales report | Join orders to customers, total them by region and draw a chart |
| Clean a contact list | Tidy text, remove repeats, check rows against rules and mask personal details |
| Predict exam scores | Train a model, check its accuracy and see what matters most |
| Forecast monthly sales | Continue five years of sales for another year |
| Did the new page work? | Compare two versions of a web page with statistical tests |
| Match misspelt names | Link invoices to suppliers when the names are written differently |

## Build a workflow

This workflow totals the example orders by product.

1. Open a new tab with **+** in the top bar.
2. Drag **File Input** onto the canvas. Under **File**, enter `shop_orders.csv`, which comes with Loomflow. To use your own data, choose or upload a file instead.
3. Drag **Formula** onto the canvas, and connect the output of File Input to it by dragging from one to the other.
4. In Formula, add a column called `Revenue` with the formula `[Quantity] * [UnitPrice]`. Type `[` to choose from the columns of your data.
5. Add **Summarize**. Group by `Product`, and add the sum of `Revenue`.
6. Add **Sort**, and order by the new total from high to low.
7. Select **Run**.

To save the result, add **File Output** and choose a format. A file name without a folder is saved in the [outputs folder](configuration.md#where-files-are-kept).

## Save your work

Press `Ctrl S` to save the workflow in Loomflow, which also makes it available to schedules. Use **File > Save to a file** for a copy that you can share or keep in version control.

## Next steps

- Learn about caching, containers and schedules in the [user guide](user-guide.md).
- Connect a database or a bucket with the [connector guide](connectors.md).
- Look up a tool in the [tool reference](tool-reference.md).
