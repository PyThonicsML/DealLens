import xlwings as xw

def refresh_excel():
    filename = "/Users/jasondavitt/Desktop/Deallens_the reference/2026.02.25 Mixed Use Dev Proforma - Maple Avenue.xlsx"
    print(f"Opening {filename} with xlwings...")
    # visible=True might be needed on Mac to avoid weird background state, but we'll try False
    app = xw.App(visible=False)
    try:
        wb = app.books.open(filename)
        # Touch a cell
        sheet = wb.sheets['Sources_Uses_Monthly_CF']
        val = sheet.range('AA1000').value
        sheet.range('AA1000').value = "TRIGGER RECALC"
        app.calculate()
        sheet.range('AA1000').value = val if val is not None else ""
        app.calculate()
        
        print("Saving...")
        wb.save()
        wb.close()
        print("Done.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        app.quit()
        
if __name__ == "__main__":
    refresh_excel()
