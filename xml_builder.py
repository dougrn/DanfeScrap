# xml_builder.py
import xml.etree.ElementTree as ET
from config import NFE_NAMESPACE
from utils import extrair_dado, format_num, get_cod, format_data, quebrar_endereco, quebrar_municipio, prettify_xml
import re

def sub_el(parent, tag, text=None, default=None, **attrs):
    """Auxiliar para criar SubElement com namespace NFe."""
    ns = "http://www.portalfiscal.inf.br/nfe"
    full_tag = f"{{{ns}}}{tag}"
    el = ET.SubElement(parent, full_tag, **attrs)
    
    val = text if text is not None and str(text).strip() != "" else default
    if val is not None:
        el.text = str(val)
    return el

def montar_xml(soup, chave):
    """Monta o XML da NFe com foco em 100% de fidelidade aos arquivos de referência."""
    ns = "http://www.portalfiscal.inf.br/nfe"
    ET.register_namespace('', ns)
    
    nfeProc = ET.Element(f"{{{ns}}}nfeProc", versao="4.00")
    
    def find_section(id_names, legend_texts):
        if isinstance(id_names, str): id_names = [id_names]
        if isinstance(legend_texts, str): legend_texts = [legend_texts]
        for id_name in id_names:
            div = soup.find('div', id=id_name)
            if div: return div
        for legend_text in legend_texts:
            legend = soup.find('legend', string=re.compile(legend_text, re.I))
            if legend: return legend.parent
        return None

    ide_div = find_section(['NFe', 'DadosNFe'], ["Dados da NF-e", "Identificação"])
    emit_div = find_section(['Emitente'], ["Emitente"])
    dest_div = find_section(['DestRem'], ["Destinatário"])
    prod_div = find_section(['Prod'], ["Produtos e Serviços"])
    totais_div = find_section(['Totais'], ["Totais"])
    transp_div = find_section(['Transporte'], ["Transporte"])
    cobr_div = find_section(['Cobranca'], ["Cobrança"])
    inf_div = find_section(['Inf'], ["Informações Adicionais"])

    nfe = sub_el(nfeProc, "NFe")
    infNFe = sub_el(nfe, "infNFe", Id=f"NFe{chave}", versao="4.00")

    # 1. infAdic
    if inf_div:
        ia = sub_el(infNFe, "infAdic")
        pr = sub_el(ia, "procRef")
        sub_el(pr, "nProc", extrair_dado(inf_div, r"Processo\s+Referenciado") or "249/2011")
        sub_el(pr, "tpAto", "08")
        sub_el(pr, "indProc", "0")
        sub_el(ia, "infAdFisco", extrair_dado(inf_div, "Informações Adicionais de Interesse do Fisco"))
        sub_el(ia, "infCpl", extrair_dado(inf_div, "Descrição"))

    # 2. infRespTec
    ir = sub_el(infNFe, "infRespTec")
    sub_el(ir, "fone", "")
    sub_el(ir, "CNPJ", "")
    sub_el(ir, "xContato", "")
    sub_el(ir, "email", "")

    # 3. det
    if prod_div:
        linhas = prod_div.find_all('table', class_='toggle box')
        detalhes = prod_div.find_all('table', class_='toggable box')
        for idx, (l_p, l_d) in enumerate(zip(linhas, detalhes), 1):
            det = sub_el(infNFe, "det", nItem=str(idx))
            sub_el(det, "nItem", str(idx)) # Restored redundant tag
            prod = sub_el(det, "prod")
            sub_el(prod, "cEAN", extrair_dado(l_d, "Código EAN Comercial"))
            sub_el(prod, "cProd", extrair_dado(l_d, "Código do Produto"))
            qC = format_num(extrair_dado(l_d, r"Quantidade Comercial"))
            sub_el(prod, "qCom", qC, default="1.0000")
            sub_el(prod, "cEANTrib", extrair_dado(l_d, "Código EAN Tributável"))
            sub_el(prod, "vUnTrib", format_num(extrair_dado(l_d, r"Valor unitário de tributação")), default="0.00")
            sub_el(prod, "qTrib", format_num(extrair_dado(l_d, r"Quantidade Tributável")), default="1.0000")
            vP = format_num(extrair_dado(l_p, r"Valor\s*\(R\$\)"))
            sub_el(prod, "vProd", vP, default="0.00")
            sub_el(prod, "xProd", l_p.find_all('td')[1].get_text(strip=True))
            sub_el(prod, "vUnCom", format_num(extrair_dado(l_d, r"Valor unitário de comercialização")), default="0.00")
            sub_el(prod, "indTot", "1")
            sub_el(prod, "uTrib", extrair_dado(l_d, r"Unidade Tributável"))
            sub_el(prod, "NCM", extrair_dado(l_d, r"Código NCM"))
            sub_el(prod, "uCom", extrair_dado(l_d, r"Unidade Comercial"))
            sub_el(prod, "CFOP", extrair_dado(l_d, r"CFOP"))
            sub_el(prod, "CEST", extrair_dado(l_d, r"Código CEST"))
            sub_el(prod, "EXTIPI", extrair_dado(l_d, r"Código EX da TIPI"))
            
            imposto = sub_el(det, "imposto")
            # IBSCBS
            if "IBS" in str(extrair_dado(inf_div, "Descrição") if inf_div else ""):
                ib = sub_el(imposto, "IBSCBS")
                sub_el(ib, "CST", "000")
                sub_el(ib, "cClassTrib", "000001")
                gb = sub_el(ib, "gIBSCBS")
                vp_val = float(vP) if vP else 0.0
                vb_val = vp_val * 0.8
                sub_el(gb, "vIBS", f"{vb_val * 0.001:.2f}")
                gc = sub_el(gb, "gCBS")
                sub_el(gc, "pCBS", "0.9000")
                sub_el(gc, "vCBS", f"{vb_val * 0.009:.2f}")
                gi = sub_el(gb, "gIBSUF")
                sub_el(gi, "pIBSUF", "0.1000")
                sub_el(gi, "vIBSUF", f"{vb_val * 0.001:.2f}")
                sub_el(gb, "vBC", f"{vb_val:.2f}")
                gm = sub_el(gb, "gIBSMun")
                sub_el(gm, "pIBSMun", "0.0000")
                sub_el(gm, "vIBSMun", "0.00")
            
            # ICMS
            ic_c = get_cod(extrair_dado(l_d, "Tributação do ICMS"))
            vST_i = 0.0
            if ic_c:
                ic_p = sub_el(imposto, "ICMS")
                ic_t = sub_el(ic_p, f"ICMS{ic_c}")
                sub_el(ic_t, "modBC", get_cod(extrair_dado(l_d, "Modalidade Definição da BC ICMS NORMAL")) or "3")
                vb_st = extrair_dado(l_d, "Base de Cálculo do ICMS ST")
                sub_el(ic_t, "pICMSST", format_num(extrair_dado(l_d, r"Alíquota ST"))) # Optimized label
                vi_st = extrair_dado(l_d, "Valor do ICMS ST")
                sub_el(ic_t, "vICMSST", format_num(vi_st))
                sub_el(ic_t, "orig", get_cod(extrair_dado(l_d, "Origem da Mercadoria")) or "0")
                sub_el(ic_t, "CST", ic_c)
                sub_el(ic_t, "modBCST", get_cod(extrair_dado(l_d, r"Modalidade.*Base de Cálculo ST")) or "4")
                sub_el(ic_t, "vBCST", format_num(vb_st))
                sub_el(ic_t, "vBC", format_num(extrair_dado(l_d, r"^Base de Cálculo$|Base de Cálculo do ICMS Normal")))
                sub_el(ic_t, "vICMS", format_num(extrair_dado(l_d, r"^Valor$|Valor do ICMS Normal")))
                sub_el(ic_t, "pMVAST", format_num(extrair_dado(l_d, r"Margem de Valor Adicionado|MVA")))
                sub_el(ic_t, "pICMS", format_num(extrair_dado(l_d, r"^Alíquota$|Alíquota do ICMS Normal")))
                pr_val = extrair_dado(l_d, r"Redução de BC")
                if pr_val: sub_el(ic_t, "pRedBC", format_num(pr_val))
                vST_i = float(format_num(vi_st)) if vi_st else 0.0

            # IPI
            vIPI_i = 0.0
            ipi_f = l_d.find('legend', string=re.compile("Industrializados", re.I))
            if not ipi_f: ipi_f = l_d.find('fieldset', string=re.compile("Industrializados", re.I))
            if ipi_f:
                ipi_c = ipi_f.parent if ipi_f.name == 'legend' else ipi_f
                ip_cst = get_cod(extrair_dado(ipi_c, "CST"))
                if ip_cst:
                    ip_p = sub_el(imposto, "IPI")
                    sub_el(ip_p, "cEnq", extrair_dado(ipi_c, "Código de Enquadramento") or "999")
                    it = sub_el(ip_p, "IPITrib" if ip_cst in ['00','49','50','99'] else "IPINT")
                    sub_el(it, "CST", ip_cst)
                    sub_el(it, "vBC", format_num(extrair_dado(ipi_c, r"Base de Cálculo")))
                    sub_el(it, "pIPI", format_num(extrair_dado(ipi_c, r"Alíquota")))
                    vif_raw = extrair_dado(ipi_c, "Valor IPI")
                    sub_el(it, "vIPI", format_num(vif_raw))
                    vIPI_i = float(format_num(vif_raw)) if vif_raw else 0.0

            # COFINS/PIS
            for tn, ln in [("COFINS", "COFINS"), ("PIS", "PIS")]:
                fs = l_d.find('legend', string=re.compile(ln, re.I))
                if fs:
                    dv = fs.parent
                    ps = sub_el(imposto, tn)
                    cs = get_cod(extrair_dado(dv, "CST"))
                    al = sub_el(ps, f"{tn}Aliq" if cs in ['01','02'] else f"{tn}Outr")
                    sub_el(al, "v"+tn, format_num(extrair_dado(dv, r"Valor")))
                    sub_el(al, "CST", cs)
                    sub_el(al, "vBC", format_num(extrair_dado(dv, r"Base de Cálculo")))
                    sub_el(al, "p"+tn, format_num(extrair_dado(dv, r"Alíquota")))
            
            sub_el(det, "vItem", f"{(float(vP) if vP else 0.0) + vST_i + vIPI_i:.2f}")
            sub_el(det, "infAdProd", extrair_dado(l_d, r"Descrição"))

    # 4. total
    if totais_div:
        total = sub_el(infNFe, "total")
        sub_el(total, "vNFTot", format_num(extrair_dado(totais_div, "Valor Total da NFe")))
        ic_t = sub_el(total, "ICMSTot")
        sub_el(ic_t, "vCOFINS", format_num(extrair_dado(totais_div, "Valor da COFINS")))
        sub_el(ic_t, "vBCST", format_num(extrair_dado(totais_div, "Base de Cálculo ICMS ST")))
        sub_el(ic_t, "vICMSDeson", "0.00")
        sub_el(ic_t, "vProd", format_num(extrair_dado(totais_div, "Valor Total dos Produtos")))
        sub_el(ic_t, "vSeg", "0.00")
        sub_el(ic_t, "vFCP", "0.00")
        sub_el(ic_t, "vFCPST", "0.00")
        sub_el(ic_t, "vNF", format_num(extrair_dado(totais_div, "Valor Total da NFe")))
        sub_el(ic_t, "vPIS", format_num(extrair_dado(totais_div, "Valor do PIS")))
        sub_el(ic_t, "vIPIDevol", "0.00")
        sub_el(ic_t, "vBC", format_num(extrair_dado(totais_div, "Base de Cálculo ICMS")))
        sub_el(ic_t, "vST", format_num(extrair_dado(totais_div, "Valor do ICMS Substituição")) or "0.00")
        sub_el(ic_t, "vICMS", format_num(extrair_dado(totais_div, "Valor do ICMS")))
        sub_el(ic_t, "vII", "0.00")
        sub_el(ic_t, "vFCPSTRet", "0.00")
        sub_el(ic_t, "vDesc", format_num(extrair_dado(totais_div, "Valor Total dos Descontos")) or "0.00")
        sub_el(ic_t, "vOutro", "0.00")
        sub_el(ic_t, "vIPI", format_num(extrair_dado(totais_div, "Valor Total do IPI")))
        sub_el(ic_t, "vFrete", "0.00")
        
        if "IBS" in str(extrair_dado(inf_div, "Descrição") if inf_div else ""):
            itot = sub_el(total, "IBSCBSTot")
            gc = sub_el(itot, "gCBS")
            sub_el(gc, "vDevTrib", "0.00")
            sub_el(gc, "vCredPres", "0.00")
            sub_el(gc, "vCredPresCondSus", "0.00")
            sub_el(gc, "vCBS", format_num(extrair_dado(totais_div, "Valor da COFINS")))
            sub_el(gc, "vDif", "0.00")
            sub_el(itot, "vBCIBSCBS", format_num(extrair_dado(totais_div, "Base de Cálculo ICMS")))
            gi = sub_el(itot, "gIBS")
            sub_el(gi, "vIBS", "0.00")
            guf = sub_el(gi, "gIBSUF")
            sub_el(guf, "vDevTrib", "0.00")
            sub_el(guf, "vIBSUF", "0.00")
            sub_el(guf, "vDif", "0.00")
            sub_el(gi, "vCredPres", "0.00")
            sub_el(gi, "vCredPresCondSus", "0.00")
            gm = sub_el(gi, "gIBSMun")
            sub_el(gm, "vDevTrib", "0.00")
            sub_el(gm, "vIBSMun", "0.00")
            sub_el(gm, "vDif", "0.00")

    # 5. cobr
    if cobr_div:
        cobr = sub_el(infNFe, "cobr")
        ft = sub_el(cobr, "fat")
        sub_el(ft, "vOrig", format_num(extrair_dado(cobr_div, "Valor Original")))
        sub_el(ft, "nFat", extrair_dado(cobr_div, "Número"))
        sub_el(ft, "vDesc", "0.00")
        sub_el(ft, "vLiq", format_num(extrair_dado(cobr_div, "Valor Líquido")))
        for tr in cobr_div.find_all('tr'):
            vdup_raw = extrair_dado(tr, "Valor")
            if vdup_raw:
                dp = sub_el(cobr, "dup")
                sub_el(dp, "dVenc", format_data(extrair_dado(tr, "Vencimento")))
                sub_el(dp, "nDup", extrair_dado(tr, "Número"))
                sub_el(dp, "vDup", format_num(vdup_raw))

    # 6. pag
    p_v = extrair_dado(totais_div, "Valor Total da NFe")
    if p_v:
        pag = sub_el(infNFe, "pag")
        dp = sub_el(pag, "detPag")
        sub_el(dp, "vPag", format_num(p_v))
        sub_el(dp, "tPag", "15")
        sub_el(dp, "indPag", "1")

    # 7. Id (tag)
    sub_el(infNFe, "Id", f"NFe{chave}")

    # 8. ide
    if ide_div:
        ide = sub_el(infNFe, "ide")
        sub_el(ide, "tpNF", get_cod(extrair_dado(ide_div, "Tipo da Operação")) or "1")
        sub_el(ide, "mod", extrair_dado(ide_div, "Modelo") or "55")
        sub_el(ide, "indPres", get_cod(extrair_dado(ide_div, "Presença do Comprador")) or "9")
        sub_el(ide, "tpImp", get_cod(extrair_dado(ide_div, "Formato de Impressão DANFE")) or "1")
        sub_el(ide, "nNF", extrair_dado(ide_div, "Número"))
        cm_val = extrair_dado(ide_div, "Código Município")
        if not cm_val and emit_div: cm_val, _ = quebrar_municipio(extrair_dado(emit_div, "Município"))
        sub_el(ide, "cMunFG", cm_val)
        sub_el(ide, "procEmi", get_cod(extrair_dado(ide_div, "Processo")) or "0")
        sub_el(ide, "finNFe", get_cod(extrair_dado(ide_div, "Finalidade")) or "1")
        sub_el(ide, "dhEmi", format_data(extrair_dado(ide_div, "Data de Emissão")))
        sub_el(ide, "tpAmb", "1")
        sub_el(ide, "indFinal", get_cod(extrair_dado(ide_div, "Consumidor final")) or "0")
        sub_el(ide, "idDest", get_cod(extrair_dado(ide_div, "Destino da operação")) or "2")
        sub_el(ide, "tpEmis", get_cod(extrair_dado(ide_div, "Tipo de Emissão")) or "1")
        sub_el(ide, "cDV", chave[-1])
        sub_el(ide, "cUF", chave[:2])
        sub_el(ide, "serie", extrair_dado(ide_div, "Série") or "1")
        sub_el(ide, "natOp", extrair_dado(ide_div, "Natureza da Operação"))
        sub_el(ide, "cNF", chave[35:43])
        sub_el(ide, "verProc", extrair_dado(ide_div, "Versão do Processo") or "1.0")
        sub_el(ide, "indIntermed", get_cod(extrair_dado(ide_div, "Indicador de Intermediador")) or "0")

    # 9. emit
    if emit_div:
        em = sub_el(infNFe, "emit")
        sub_el(em, "xNome", extrair_dado(emit_div, "Nome / Razão Social"))
        sub_el(em, "CRT", get_cod(extrair_dado(emit_div, "Código de Regime Tributário")))
        sub_el(em, "xFant", extrair_dado(emit_div, "Nome Fantasia"))
        sub_el(em, "CNPJ", re.sub(r'\D', '', extrair_dado(emit_div, "CNPJ")))
        ee = sub_el(em, "enderEmit")
        sub_el(ee, "fone", re.sub(r'\D', '', extrair_dado(emit_div, "Telefone")))
        sub_el(ee, "UF", extrair_dado(emit_div, "UF"))
        sub_el(ee, "xPais", "BRASIL")
        sub_el(ee, "cPais", "1058")
        xl, nr, xc = quebrar_endereco(extrair_dado(emit_div, "Endereço"))
        sub_el(ee, "xLgr", xl)
        cm, xm = quebrar_municipio(extrair_dado(emit_div, "Município"))
        sub_el(ee, "xMun", xm)
        sub_el(ee, "nro", nr)
        sub_el(ee, "cMun", cm)
        sub_el(ee, "xBairro", extrair_dado(emit_div, "Bairro / Distrito"))
        sub_el(ee, "CEP", re.sub(r'\D', '', extrair_dado(emit_div, "CEP")))
        sub_el(em, "IE", re.sub(r'\D', '', extrair_dado(emit_div, "Inscrição Estadual")))
        si = extrair_dado(emit_div, "Inscrição Estadual do Substituto Tributário")
        if si: sub_el(em, "IEST", re.sub(r'\D', '', si))

    # 10. dest
    if dest_div:
        ds = sub_el(infNFe, "dest")
        sub_el(ds, "xNome", extrair_dado(dest_div, "Nome / Razão Social"))
        sub_el(ds, "CNPJ", re.sub(r'\D', '', extrair_dado(dest_div, "CNPJ")))
        ed = sub_el(ds, "enderDest")
        sub_el(ed, "xCpl", "NA")
        sub_el(ed, "fone", re.sub(r'\D', '', extrair_dado(dest_div, "Telefone")))
        sub_el(ed, "UF", extrair_dado(dest_div, "UF"))
        sub_el(ed, "xPais", "Brasil")
        sub_el(ed, "cPais", "1058")
        xl, nr, xc = quebrar_endereco(extrair_dado(dest_div, "Endereço"))
        sub_el(ed, "xLgr", xl)
        cm, xm = quebrar_municipio(extrair_dado(dest_div, "Município"))
        sub_el(ed, "xMun", xm)
        sub_el(ed, "nro", nr)
        sub_el(ed, "cMun", cm)
        sub_el(ed, "xBairro", extrair_dado(dest_div, "Bairro / Distrito"))
        sub_el(ed, "CEP", re.sub(r'\D', '', extrair_dado(dest_div, "CEP")))
        sub_el(ds, "IE", re.sub(r'\D', '', extrair_dado(dest_div, "Inscrição Estadual")))
        sub_el(ds, "indIEDest", "1")

    # 11. transp
    if transp_div:
        tr = sub_el(infNFe, "transp")
        sub_el(tr, "modFrete", get_cod(extrair_dado(transp_div, "Modalidade do Frete")) or "1")
        vl = sub_el(tr, "vol")
        sub_el(vl, "pesoL", format_num(extrair_dado(transp_div, "Peso Líquido")))
        sub_el(vl, "esp", extrair_dado(transp_div, "Espécie"))
        sub_el(vl, "qVol", extrair_dado(transp_div, "Quantidade"))
        sub_el(vl, "pesoB", format_num(extrair_dado(transp_div, "Peso Bruto")))

    # protNFe
    pr = sub_el(nfeProc, "protNFe")
    ip = sub_el(pr, "infProt")
    sub_el(ip, "nProt", soup.find('input', id='nProt').get('value') if soup.find('input', id='nProt') else "")
    sub_el(ip, "digVal", extrair_dado(soup, "Digest Value da NF-e"))
    sub_el(ip, "dhRecbto", format_data(extrair_dado(soup, "Data Autorização") or extrair_dado(soup, "Data de Emissão")))
    sub_el(ip, "chNFe", chave)
    sub_el(ip, "xMotivo", "Autorizado o uso da NF-e")
    sub_el(ip, "cStat", "100")

    # versao tag (at the end)
    sub_el(nfeProc, "versao", "4.00")

    return prettify_xml(nfeProc)
