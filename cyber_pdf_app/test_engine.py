import os
import fitz
import pdf_engine

def run_self_check():
    print("[TESTING] Initializing engine self-checks...")
    
    # 1. Create a dummy test PDF
    dummy_path1 = "test_dummy1.pdf"
    dummy_path2 = "test_dummy2.pdf"
    merged_path = "test_merged.pdf"
    watermarked_path = "test_watermarked.pdf"
    
    try:
        # Create doc 1
        doc1 = fitz.open()
        page1 = doc1.new_page(width=612, height=792)
        page1.insert_text((72, 72), "CYBERPUNK PDF ENGINE TEST DOC 1", fontsize=16, fontname="courier")
        doc1.save(dummy_path1)
        doc1.close()
        print("[OK] Created test_dummy1.pdf")

        # Create doc 2
        doc2 = fitz.open()
        page2 = doc2.new_page(width=612, height=792)
        page2.insert_text((72, 72), "CYBERPUNK PDF ENGINE TEST DOC 2", fontsize=16, fontname="courier")
        doc2.save(dummy_path2)
        doc2.close()
        print("[OK] Created test_dummy2.pdf")

        # 2. Test Merging
        print("[TESTING] Running merge operation...")
        pdf_engine.merge_pdfs([dummy_path1, dummy_path2], merged_path)
        assert os.path.exists(merged_path), "Merge output file missing."
        
        # Verify page count
        with fitz.open(merged_path) as m_doc:
            assert len(m_doc) == 2, f"Expected 2 pages, got {len(m_doc)}"
        print("[OK] Merge completed successfully.")

        # 3. Test Watermarking
        print("[TESTING] Running watermark operation...")
        pdf_engine.add_watermark(merged_path, watermarked_path, "TEST SECURE", 0.5, 30, "Helvetica-Bold", 36, "#ff007f")
        assert os.path.exists(watermarked_path), "Watermark output file missing."
        print("[OK] Watermark stamp applied successfully.")

        print("\n[SUCCESS] ALL CORE PDF ENGINE ALGORITHMS COMPLETED CHECKS SUCCESSFULLY!")

    except Exception as e:
        print(f"\n[FAIL] Test suite caught exception: {e}")
    finally:
        # Clean up files
        for path in [dummy_path1, dummy_path2, merged_path, watermarked_path]:
            if os.path.exists(path):
                try:
                    os.remove(path)
                except:
                    pass

if __name__ == "__main__":
    run_self_check()
