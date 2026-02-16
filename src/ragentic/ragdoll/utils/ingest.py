import os
import re
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import subprocess
import tempfile
import logging

from bs4 import BeautifulSoup
from django.utils import timezone
from django.db import transaction

from ragdoll.models import DocumentSource, DocumentSection, CrossReference, ProcessingJob

logger = logging.getLogger(__name__)

class AsciiDocParser:
    """
    Parses AsciiDoc files and extracts structured content and metadata
    """
    
    def __init__(self):
        self.attribute_pattern = re.compile(r'^:([a-zA-Z0-9_-]+):\s*(.*?)$', re.MULTILINE)
        self.section_pattern = re.compile(r'^(=+)\s+(.+)$', re.MULTILINE)
        self.anchor_pattern = re.compile(r'^\[id="([^"]+)"\]$', re.MULTILINE)
        self.xref_pattern = re.compile(r'xref:([^[]+)\[([^\]]*)\]', re.IGNORECASE)
        self.include_pattern = re.compile(r'^include::([^[]+)\[([^\]]*)\]$', re.MULTILINE)
        
    def parse_file(self, file_path: str) -> Dict:
        """
        Parse an AsciiDoc file and extract structured content
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return None
            
        return self._parse_content(content, file_path)
    
    def _parse_content(self, content: str, file_path: str) -> Dict:
        """
        Parse AsciiDoc content and extract metadata and sections
        """
        result = {
            'file_path': file_path,
            'attributes': {},
            'sections': [],
            'cross_references': [],
            'includes': []
        }
        
        # Extract document attributes
        result['attributes'] = self._extract_attributes(content)
        
        # Extract sections and hierarchy
        result['sections'] = self._extract_sections(content)
        
        # Extract cross-references
        result['cross_references'] = self._extract_cross_references(content)
        
        # Extract includes
        result['includes'] = self._extract_includes(content)
        
        return result
    
    def _extract_attributes(self, content: str) -> Dict[str, str]:
        """Extract AsciiDoc attributes from document header"""
        attributes = {}
        
        # Find all attribute definitions
        for match in self.attribute_pattern.finditer(content):
            attr_name = match.group(1)
            attr_value = match.group(2).strip()
            attributes[attr_name] = attr_value
            
        return attributes
    
    def _extract_sections(self, content: str) -> List[Dict]:
        """Extract document sections with hierarchy"""
        sections = []
        lines = content.split('\n')
        current_section = None
        section_content = []
        anchor_id = None
        
        for i, line in enumerate(lines):
            # Check for anchor before section
            anchor_match = self.anchor_pattern.match(line.strip())
            if anchor_match:
                anchor_id = anchor_match.group(1)
                continue
                
            # Check for section heading
            section_match = self.section_pattern.match(line.strip())
            
            if section_match:
                # Save previous section if exists
                if current_section:
                    current_section['content'] = '\n'.join(section_content).strip()
                    current_section['word_count'] = len(current_section['content'].split())
                    sections.append(current_section)
                
                # Start new section
                level = len(section_match.group(1)) - 1  # Convert = count to level (0-based)
                title = section_match.group(2).strip()
                
                current_section = {
                    'title': title,
                    'level': level,
                    'anchor': anchor_id,
                    'line_number': i + 1,
                    'content': '',
                    'word_count': 0
                }
                
                section_content = []
                anchor_id = None
            else:
                # Add line to current section content
                if current_section:
                    section_content.append(line)
        
        # Add final section
        if current_section:
            current_section['content'] = '\n'.join(section_content).strip()
            current_section['word_count'] = len(current_section['content'].split())
            sections.append(current_section)
            
        return sections
    
    def _extract_cross_references(self, content: str) -> List[Dict]:
        """Extract cross-references (xref links)"""
        references = []
        
        for match in self.xref_pattern.finditer(content):
            target = match.group(1).strip()
            link_text = match.group(2).strip() if match.group(2) else ''
            
            references.append({
                'target': target,
                'link_text': link_text,
                'type': 'xref'
            })
            
        return references
    
    def _extract_includes(self, content: str) -> List[Dict]:
        """Extract include directives"""
        includes = []
        
        for match in self.include_pattern.finditer(content):
            target = match.group(1).strip()
            attributes = match.group(2).strip() if match.group(2) else ''
            
            includes.append({
                'target': target,
                'attributes': attributes,
                'type': 'include'
            })
            
        return includes

class AsciiDocRenderer:
    """
    Renders AsciiDoc content to HTML using Asciidoctor
    """
    
    def __init__(self):
        self.asciidoctor_cmd = self._find_asciidoctor()
        
    def _find_asciidoctor(self) -> Optional[str]:
        """Find Asciidoctor executable"""
        try:
            result = subprocess.run(['which', 'asciidoctor'], 
                                  capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            logger.warning("Asciidoctor not found. HTML rendering will be disabled.")
            return None
    
    def render_to_html(self, content: str, attributes: Dict[str, str] = None) -> Optional[str]:
        """Render AsciiDoc content to HTML"""
        if not self.asciidoctor_cmd:
            return None
            
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.adoc', delete=False) as f:
                f.write(content)
                temp_path = f.name
            
            # Build command
            cmd = [self.asciidoctor_cmd, '-s', '-o', '-', temp_path]
            
            # Add attributes if provided
            if attributes:
                for key, value in attributes.items():
                    cmd.extend(['-a', f'{key}={value}'])
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # Clean up
            os.unlink(temp_path)
            
            return result.stdout
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Asciidoctor rendering failed: {e.stderr}")
            return None
        except Exception as e:
            logger.error(f"Error rendering AsciiDoc: {e}")
            return None

class DocumentIngestionPipeline:
    """
    Main ingestion pipeline for OpenShift documentation
    """
    
    def __init__(self):
        self.parser = AsciiDocParser()
        self.renderer = AsciiDocRenderer()
        
    def ingest_directory(self, repo_path: str, patterns: List[str] = None, 
                        job_id: str = None) -> Dict:
        """
        Ingest all AsciiDoc files from a directory
        """
        if patterns is None:
            patterns = ['**/*.adoc']
            
        repo_path = Path(repo_path)
        files_to_process = []
        
        # Find all matching files
        for pattern in patterns:
            files_to_process.extend(repo_path.glob(pattern))
        
        logger.info(f"Found {len(files_to_process)} files to process")
        
        # Update job if provided
        if job_id:
            self._update_job_progress(job_id, total_items=len(files_to_process))
        
        results = {
            'processed': 0,
            'skipped': 0,
            'errors': 0,
            'created_sources': 0,
            'created_sections': 0,
            'error_files': []
        }
        
        for i, file_path in enumerate(files_to_process):
            try:
                result = self.ingest_file(str(file_path), repo_path)
                if result:
                    results['processed'] += 1
                    results['created_sources'] += result.get('created_sources', 0)
                    results['created_sections'] += result.get('created_sections', 0)
                else:
                    results['skipped'] += 1
                    
            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                results['errors'] += 1
                results['error_files'].append(str(file_path))
            
            # Update progress
            if job_id and (i + 1) % 10 == 0:
                progress = ((i + 1) / len(files_to_process)) * 100
                self._update_job_progress(job_id, processed_items=i + 1, 
                                        progress_percentage=progress)
        
        return results
    
    def ingest_file(self, file_path: str, repo_root: str = None) -> Optional[Dict]:
        """
        Ingest a single AsciiDoc file
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            logger.warning(f"File not found: {file_path}")
            return None
            
        # Parse the file
        parsed_data = self.parser.parse_file(str(file_path))
        if not parsed_data:
            return None
        
        # Determine relative path
        if repo_root:
            relative_path = file_path.relative_to(repo_root)
        else:
            relative_path = file_path
            
        return self._save_to_database(parsed_data, str(relative_path), file_path)
    
    def _save_to_database(self, parsed_data: Dict, relative_path: str, 
                         full_path: Path) -> Dict:
        """
        Save parsed document data to database
        """
        result = {'created_sources': 0, 'created_sections': 0}
        
        with transaction.atomic():
            # Get file stats
            stat = full_path.stat()
            
            # Determine product type from path
            product_type = self._determine_product_type(relative_path)
            
            # Get or create DocumentSource
            source, created = DocumentSource.objects.get_or_create(
                file_path=relative_path,
                defaults={
                    'file_name': full_path.name,
                    'product_type': product_type,
                    'content_type': parsed_data['attributes'].get('_mod-docs-content-type', 'UNKNOWN'),
                    'last_modified': timezone.make_aware(datetime.fromtimestamp(stat.st_mtime)),
                    'file_size': stat.st_size,
                }
            )
            
            if created:
                result['created_sources'] = 1
            
            # Clear existing sections if updating
            if not created:
                source.sections.all().delete()
            
            # Create sections
            for i, section_data in enumerate(parsed_data['sections']):
                section = DocumentSection.objects.create(
                    source=source,
                    doc_id=section_data.get('anchor', f"{source.file_name}_{i}"),
                    title=section_data['title'],
                    heading_level=section_data['level'],
                    anchor=section_data.get('anchor'),
                    content=section_data['content'],
                    word_count=section_data['word_count'],
                    context=parsed_data['attributes'].get('context'),
                    description=parsed_data['attributes'].get('description'),
                    product_version=parsed_data['attributes'].get('product-version'),
                    section_order=i,
                    rendered_content=self.renderer.render_to_html(
                        section_data['content'], 
                        parsed_data['attributes']
                    ) if self.renderer.asciidoctor_cmd else ''
                )
                result['created_sections'] += 1
            
            # Handle cross-references (can be processed later in a separate task)
            # This would require resolving references across documents
            
        return result
    
    def _determine_product_type(self, file_path: str) -> str:
        """
        Determine OpenShift product type from file path
        """
        path_parts = file_path.lower().split('/')
        
        # Map directory patterns to product types
        product_mapping = {
            'rosa': 'rosa',
            'microshift': 'microshift',
            'osd': 'openshift-dedicated',
            'okd': 'okd',
            'welcome': 'openshift-container-platform',
            'architecture': 'openshift-container-platform',
            'installing': 'openshift-container-platform',
            'operators': 'openshift-container-platform',
        }
        
        for part in path_parts:
            if part in product_mapping:
                return product_mapping[part]
        
        # Default to container platform
        return 'openshift-container-platform'
    
    def _update_job_progress(self, job_id: str, **kwargs):
        """Update job progress in database"""
        try:
            job = ProcessingJob.objects.get(job_id=job_id)
            for key, value in kwargs.items():
                setattr(job, key, value)
            job.save(update_fields=list(kwargs.keys()) + ['updated_at'])
        except ProcessingJob.DoesNotExist:
            logger.warning(f"Job {job_id} not found for progress update")

# Celery task for asynchronous ingestion
from celery import shared_task

@shared_task(bind=True)
def ingest_documentation_task(self, repo_path: str, patterns: List[str] = None):
    """
    Celery task for ingesting OpenShift documentation
    """
    # Create job record
    job = ProcessingJob.objects.create(
        job_id=self.request.id,
        job_type='ingest',
        source_path=repo_path,
        status='running',
        started_at=timezone.now(),
        parameters={'patterns': patterns or []}
    )
    
    try:
        pipeline = DocumentIngestionPipeline()
        results = pipeline.ingest_directory(repo_path, patterns, str(job.job_id))
        
        # Update job completion
        job.status = 'completed'
        job.completed_at = timezone.now()
        job.result_summary = results
        job.processed_items = results['processed']
        job.failed_items = results['errors']
        job.progress_percentage = 100.0
        job.save()
        
        return results
        
    except Exception as e:
        logger.error(f"Ingestion task failed: {e}")
        job.status = 'failed'
        job.error_message = str(e)
        job.completed_at = timezone.now()
        job.save()
        raise