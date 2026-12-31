import over;from PIL import Image
im=Image.open('/tmp/cover_raw.jpg').convert('RGB');over.redbox(im);im.save('/tmp/copertina_gara_7.png')
