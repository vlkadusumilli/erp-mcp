#!/usr/bin/env python3
import base64
import zipfile
import io
import json

# The base64 content from the MCP response
base64_content = "UEsDBBQACAgIAIMRE1sAAAAAAAAAAAAAAAALAAAANjcwMzg0My5sb2fdk0tv2kAUhff+FUdi06oFm1cD7gqRIlGFgghRFlEWk/E4nmLPuPNIob++dwxEVE2rZlsv/Bjfx5nvnmm1Wq27XtIbtpNRuzve9AZpv592LzqD8eBdkqRJco+7+ZfZ8h5XmmX4tF5hrpwwOeMC86rWxuGzfsBafPPCOswvU3y4SPqjQT/6e8bSu9o73GqzxaU0gjtt9mnsk248Wa2uNstVLJV1THERC2tjk2fxsXKsvYva/3y9JnRaCL6V6hEyx4JJEq6CAnwlxdLC8kJkvhRZ9MJPVhrBsv1Z0EyWAteec9pA7styj41hyubCGJEhN7rCzXQRXfuHSjpHS/T2jHKmTYpYG8ZLEbO6tg2GXIaekpU25rqqtFro0MvGtmBU9LgYyxPyMARhPs5//Z7YveJhCt+lK2B+G94winAgglsmXQCiFaaFLDOsjA77+WPqESWiaK4olYV9Nf0Ko5X2tpm+03BHFMiJUieKWi96sdfrjHrD/8eLJ3FrYX1FZFhOesAbsvWRLM2wLoWThPxNY6GTa4LYt2AuxcYLTPwjumMQmoYTbjZTBH54jZ5NIfBD1s0QqLFy5GuLjDl2WGqmLNUTK2UGsSPLW9KVcvsUUg0FhJvSOEQ8J1rk2quMUuHOW3SwVHQOOhSI9+hQnfDYVWV4uF2zyPgWxyLkaTA6P3VwUa7NWQOyzE9QSwcIK/f6xAcCAAC/BAAAUEsDBBQACAgIAIMRE1sAAAAAAAAAAAAAAAALAAAANjcwMzg0NS5sb2c9kM1OwzAQhO95in2AgBvy05RbRUBCQiJqc4/ceNxaWOtib0T79gQVOMzlk2Y0M7hgmgWP+2G7G7IOSRxrcYHpxXlQ5yImCfFKal4Vatv3b8N7rxwn0TxBISUVrVHNelW2VanCLNkOn/OSQ68d3XD9j54CCy7yx3Oy2ifkxLP3ORkcmqLZYGxsuR6r2j6MbW3bEUBtpqquDIqc7hYVGXVaNNmfjiedSPsIba50AJhM+GIftIG5p/2HO58dH0lOIImak0W8+bQs0CVaphxBGX6feGaTfQNQSwcIp22WtdUAAAAWAQAAUEsBAhQAFAAICAgAgxETWyv3+sQHAgAAvwQAAAsAAAAAAAAAAAAAAAAAAAAAADY3MDM4NDMubG9nUEsBAhQAFAAICAgAgxETW6dtlrXVAAAAFgEAAAsAAAAAAAAAAAAAAAAAQAIAADY3MDM4NDUubG9nUEsFBgAAAAACAAIAcgAAAE4DAAAAAA=="

try:
    # Decode base64
    decoded_bytes = base64.b64decode(base64_content)
    
    # Extract ZIP file
    with zipfile.ZipFile(io.BytesIO(decoded_bytes), 'r') as zip_file:
        file_list = zip_file.namelist()
        print(f"📁 ZIP contains files: {file_list}")
        
        for file_name in file_list:
            print(f"\n📄 === {file_name} ===")
            with zip_file.open(file_name) as file:
                content = file.read().decode('utf-8', errors='ignore')
                print(content)
                
except Exception as e:
    print(f"Error: {e}")