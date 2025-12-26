"""
创建测试用的 PDF 文件
"""
import fitz  # PyMuPDF

def create_test_pdf(filename, content_lines, title="测试文档"):
    """创建简单的测试 PDF"""
    doc = fitz.open()
    page = doc.new_page()
    
    # 添加标题
    page.insert_text((72, 72), title, fontsize=24, fontname="helv")
    
    # 添加内容
    y = 120
    for line in content_lines:
        page.insert_text((72, y), line, fontsize=12, fontname="helv")
        y += 20
    
    doc.save(filename)
    doc.close()
    print(f"Created: {filename}")

# 创建原始版本
original_content = [
    "This is the first line of the document.",
    "This is the second line.",
    "This line will be modified in the new version.",
    "This is the fourth line.",
    "This is the fifth line that remains unchanged.",
]

create_test_pdf("test_original.pdf", original_content, "Original Document")

# 创建修改版本
modified_content = [
    "This is the first line of the document.",
    "This is a NEW second line with changes.",
    "This line has been MODIFIED in this version.",
    "This is the fourth line.",
    "This is the fifth line that remains unchanged.",
    "This is a completely NEW sixth line.",
]

create_test_pdf("test_modified.pdf", modified_content, "Modified Document")

print("\nTest PDF files created successfully!")
print("- test_original.pdf")
print("- test_modified.pdf")
